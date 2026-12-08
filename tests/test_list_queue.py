from fastapi.testclient import TestClient

from app.main import app
from app.storage import storage

client = TestClient(app)


def test_unknown_status_gives_422_with_explanation():
    storage.clear()
    client.post("/items", json={"title": "Питання про ЛР2"})

    response = client.get("/items?status=lost")

    assert response.status_code == 422
    assert response.json()["detail"]


def test_filter_works_together_with_newest_first_sort():
    storage.clear()
    client.post("/items", json={"title": "Перше, чекає"})
    client.post("/items", json={"title": "Друге, вже завершене", "status": "done"})
    client.post("/items", json={"title": "Третє, чекає"})

    response = client.get("/items?status=new&sort=-created_at")

    assert response.status_code == 200
    assert [item["title"] for item in response.json()] == ["Третє, чекає", "Перше, чекає"]
