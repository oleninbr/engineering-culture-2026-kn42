"""Межі вхідних даних: A06:2025 Insecure Design, див. docs/security.md."""

from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)

# Межа з умови issue, числом: тест має падати і на коді без константи.
DESCRIPTION_MAX_LENGTH = 2000


def test_too_long_description_is_rejected_and_not_saved():
    storage.clear()
    response = client.post(
        "/items", json={"title": "Питання", "description": "x" * (DESCRIPTION_MAX_LENGTH + 1)}
    )
    assert response.status_code == 422
    assert client.get("/items").json() == []


def test_description_at_the_limit_is_accepted():
    storage.clear()
    response = client.post(
        "/items", json={"title": "Питання", "description": "x" * DESCRIPTION_MAX_LENGTH}
    )
    assert response.status_code == 201


def test_patch_cannot_grow_description_past_the_limit():
    storage.clear()
    item_id = client.post("/items", json={"title": "Питання"}).json()["id"]
    response = client.patch(
        f"/items/{item_id}", json={"description": "x" * (DESCRIPTION_MAX_LENGTH + 1)}
    )
    assert response.status_code == 422
    assert client.get(f"/items/{item_id}").json()["description"] == ""


def test_full_queue_rejects_new_items(monkeypatch):
    storage.clear()
    monkeypatch.setattr(storage, "max_items", 2, raising=False)
    client.post("/items", json={"title": "Перший"})
    client.post("/items", json={"title": "Другий"})

    response = client.post("/items", json={"title": "Третій"})

    assert response.status_code == 507
    assert len(client.get("/items").json()) == 2
