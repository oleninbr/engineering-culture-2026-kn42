"""Звіти: зведення і експорт CSV. Тести після рев'ю патча асистента (docs/ai-review.md)."""

import csv
import io

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Чиста черга і окремий робочий каталог: експорт пише файл відносно нього."""
    storage.clear()
    workdir = tmp_path / "service"
    workdir.mkdir()
    monkeypatch.chdir(workdir)
    return workdir


def test_summary_counts_statuses():
    client.post("/items", json={"title": "Перший"})
    client.post("/items", json={"title": "Другий"})

    assert client.get("/reports/summary").json()["new"] == 2


def test_export_returns_every_item_as_csv():
    client.post("/items", json={"title": "Заявка, з комою"})
    client.post("/items", json={"title": "Друга"})

    response = client.get("/reports/export.csv")

    assert response.status_code == 200
    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows[0] == ["id", "title", "status", "created_at"]
    assert [row[1] for row in rows[1:]] == ["Заявка, з комою", "Друга"]


def test_export_keeps_copy_inside_export_dir(isolated):
    client.post("/items", json={"title": "Перший"})

    client.get("/reports/export.csv", params={"filename": "today.csv"})

    assert "Перший" in (isolated / "exports" / "today.csv").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["../escape.csv", "../../escape.csv", "ABSOLUTE", "a/b.csv"])
def test_filename_cannot_leave_export_dir(isolated, name):
    # Абсолютний шлях теж усередині tmp_path: на непочиненому модулі тест не
    # має писати файли поза тимчасовою текою.
    if name == "ABSOLUTE":
        name = str(isolated.parent / "escape.csv")

    response = client.get("/reports/export.csv", params={"filename": name})

    assert response.status_code == 422
    assert list(isolated.parent.rglob("*.csv")) == []
