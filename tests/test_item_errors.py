from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


def test_empty_title_gives_422_and_nothing_is_saved():
    storage.clear()

    response = client.post("/items", json={"title": ""})

    assert response.status_code == 422
    assert client.get("/items").json() == []


def test_reading_unknown_id_gives_404():
    storage.clear()

    response = client.get("/items/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Запис не знайдено"
