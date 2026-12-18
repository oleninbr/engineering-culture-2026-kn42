"""Структуровані логи, X-Request-ID і /metrics (ЛР9)."""

import io
import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.observability import JsonFormatter, get_logger, metrics, percentile
from app.storage import storage

FIELDS = {"ts", "level", "event", "request_id", "method", "path", "status", "duration_ms"}


@pytest.fixture
def log_lines():
    """Рядки, які логер сервісу пише під час тесту, вже розібрані з JSON."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = get_logger()
    logger.addHandler(handler)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    logger.removeHandler(handler)


@pytest.fixture(autouse=True)
def clean_state():
    storage.clear()
    metrics.reset()


client = TestClient(app)


def requests_only(lines):
    return [line for line in lines if line["event"] == "request"]


def test_one_json_line_per_request_with_all_fields(log_lines):
    client.get("/items")
    client.get("/items/987654")

    rows = requests_only(log_lines())
    assert len(rows) == 2
    for row in rows:
        assert FIELDS <= set(row)
    assert rows[0]["ts"].endswith("+00:00")
    assert rows[0]["request_id"] != rows[1]["request_id"]
    assert (rows[1]["method"], rows[1]["path"], rows[1]["status"]) == ("GET", "/items/987654", 404)


def test_level_follows_status(log_lines):
    client.get("/health")
    client.get("/items/987654")
    client.post("/items", json={"title": ""})

    levels = {row["status"]: row["level"] for row in requests_only(log_lines())}
    assert levels == {200: "info", 404: "warning", 422: "warning"}


def test_request_id_header_matches_log_and_links_events(log_lines):
    response = client.post("/items", json={"title": "Питання"})

    request_id = response.headers["X-Request-ID"]
    lines = log_lines()
    created = [line for line in lines if line["event"] == "item.created"]
    assert requests_only(lines)[0]["request_id"] == request_id
    assert created[0]["request_id"] == request_id


def test_crash_inside_endpoint_is_logged_and_counted(log_lines, monkeypatch):
    def broken():
        raise RuntimeError("сховище недоступне")

    monkeypatch.setattr(storage, "list_all", broken)
    crashing = TestClient(app, raise_server_exceptions=False)

    response = crashing.get("/items")

    assert response.status_code == 500
    row = requests_only(log_lines())[0]
    assert (row["status"], row["level"], row["error"]) == (500, "error", "RuntimeError")
    assert metrics.snapshot()["errors_total"] == 1


def test_metrics_count_every_request_and_only_5xx_as_errors():
    client.get("/items")
    client.get("/items")
    client.get("/items/987654")
    client.post("/items", json={"title": ""})

    body = client.get("/metrics").json()

    assert body["requests_total"] == 4
    assert body["errors_total"] == 0
    assert body["status_codes"] == {"200": 2, "404": 1, "422": 1}
    assert body["duration_ms_p95"] > 0


def test_percentile_is_nearest_rank():
    ordered = [float(value) for value in range(1, 101)]
    assert percentile(ordered, 95) == 95.0
    assert percentile([7.0], 95) == 7.0
    assert percentile([], 95) == 0.0


def test_no_print_left_in_service_code():
    import pathlib
    import re

    sources = pathlib.Path(__file__).parent.parent.joinpath("src", "app").glob("*.py")
    for path in sources:
        assert not re.search(r"(?<![\w.])print\s*\(", path.read_text(encoding="utf-8")), path
