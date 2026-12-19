"""Пагінація черги, issue #4."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


@pytest.fixture(autouse=True)
def queue():
    storage.clear()


def fill(count: int, status: str = "new") -> None:
    for number in range(1, count + 1):
        client.post("/items", json={"title": f"Питання {number}", "status": status})


def titles(response) -> list[str]:
    return [item["title"] for item in response.json()]


def test_default_page_is_20_and_total_is_in_header():
    fill(25)

    response = client.get("/items")

    assert response.status_code == 200
    assert len(response.json()) == 20
    assert response.headers["X-Total-Count"] == "25"


def test_limit_and_offset_pick_a_slice_in_queue_order():
    fill(30)

    response = client.get("/items", params={"limit": 3, "offset": 10})

    assert titles(response) == ["Питання 11", "Питання 12", "Питання 13"]
    assert response.headers["X-Total-Count"] == "30"


def test_limit_over_100_is_cut_to_100():
    fill(120)

    response = client.get("/items", params={"limit": 500})

    assert response.status_code == 200
    assert len(response.json()) == 100


def test_offset_past_the_end_gives_empty_page():
    fill(3)

    response = client.get("/items", params={"offset": 10})

    assert response.json() == []
    assert response.headers["X-Total-Count"] == "3"


@pytest.mark.parametrize("params", [{"limit": -1}, {"offset": -1}, {"limit": 0}])
def test_negative_or_zero_limit_and_negative_offset_give_422(params):
    assert client.get("/items", params=params).status_code == 422


def test_total_counts_only_filtered_items():
    fill(4, status="new")
    fill(2, status="done")

    response = client.get("/items", params={"status": "done"})

    assert len(response.json()) == 2
    assert response.headers["X-Total-Count"] == "2"
