"""HTTP-шар сервісу: ендпойнти черги на консультацію і нічого зайвого."""

from fastapi import FastAPI, HTTPException, Response

from app import __version__
from app.config import settings
from app.models import Item, ItemCreate
from app.storage import storage

app = FastAPI(title=settings.app_name, version=__version__)

print(f"Стартує {settings.app_name}, оточення {settings.app_env}")


@app.get("/health")
def health() -> dict[str, str]:
    """Проста перевірка живості. Потрібна пайплайну і моніторингу."""
    return {"status": "ok", "version": __version__}


@app.get("/items", response_model=list[Item])
def list_items() -> list[Item]:
    return storage.list_all()


@app.post("/items", response_model=Item, status_code=201)
def create_item(payload: ItemCreate) -> Item:
    item = storage.add(payload)
    print(f"Створено запис {item.id}")
    return item


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int) -> Item:
    item = storage.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Запис не знайдено")
    return item


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int) -> Response:
    """Вийти з черги: запис зникає зі списку."""
    if not storage.remove(item_id):
        raise HTTPException(status_code=404, detail="Запис не знайдено")
    print(f"Видалено запис {item_id}")
    return Response(status_code=204)
