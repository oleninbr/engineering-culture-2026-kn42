from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


def _queued(title: str) -> int:
    response = client.post("/items", json={"title": title})
    assert response.status_code == 201
    return response.json()["id"]


def test_delete_removes_item_from_queue():
    storage.clear()
    stays = _queued("Питання про ЛР2")
    leaves = _queued("Розібрався сам")

    response = client.delete(f"/items/{leaves}")

    assert response.status_code == 204
    assert response.content == b""
    assert [item["id"] for item in client.get("/items").json()] == [stays]


def test_deleted_item_is_not_readable():
    storage.clear()
    item_id = _queued("Став у чергу помилково")

    client.delete(f"/items/{item_id}")

    assert client.get(f"/items/{item_id}").status_code == 404


def test_repeated_delete_gives_404():
    storage.clear()
    item_id = _queued("Питання про тести")

    assert client.delete(f"/items/{item_id}").status_code == 204
    assert client.delete(f"/items/{item_id}").status_code == 404


def test_delete_unknown_id_gives_404():
    storage.clear()

    assert client.delete("/items/999").status_code == 404
