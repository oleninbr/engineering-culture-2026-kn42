from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


def _queued(**fields) -> dict:
    response = client.post("/items", json={"title": "Питання про ЛР2", **fields})
    assert response.status_code == 201
    return response.json()


def test_patch_changes_only_given_fields():
    storage.clear()
    item = _queued(description="Не зрозуміло з revert")

    response = client.patch(f"/items/{item['id']}", json={"status": "in_progress"})

    assert response.status_code == 200
    updated = response.json()
    assert updated["status"] == "in_progress"
    assert updated["title"] == item["title"]
    assert updated["description"] == item["description"]
    assert updated["created_at"] == item["created_at"]


def test_patch_changes_title_and_description():
    storage.clear()
    item = _queued()

    client.patch(
        f"/items/{item['id']}",
        json={"title": "Питання про конфлікт", "description": "cherry-pick зупинився"},
    )

    stored = client.get(f"/items/{item['id']}").json()
    assert stored["title"] == "Питання про конфлікт"
    assert stored["description"] == "cherry-pick зупинився"
    assert stored["status"] == "new"


def test_patch_unknown_id_gives_404():
    storage.clear()

    assert client.patch("/items/999", json={"status": "done"}).status_code == 404


def test_patch_invalid_status_gives_422_and_keeps_item():
    storage.clear()
    item = _queued()

    response = client.patch(f"/items/{item['id']}", json={"status": "lost"})

    assert response.status_code == 422
    assert client.get(f"/items/{item['id']}").json()["status"] == "new"
