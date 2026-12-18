"""HTTP-шар сервісу: ендпойнти черги на консультацію і нічого зайвого."""

from fastapi import FastAPI, HTTPException, Response

from app import __version__
from app.config import settings
from app.models import Item, ItemCreate, ItemStatus, ItemUpdate
from app.storage import QueueFullError, storage
from app.summary import router as summary_router

app = FastAPI(title=settings.app_name, version=__version__, lifespan=settings.lifespan)

print(f"Стартує {settings.app_name}, оточення {settings.app_env}")
app.include_router(summary_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Проста перевірка живості. Потрібна пайплайну і моніторингу."""
    return {"status": "ok", "version": __version__}


@app.get("/items", response_model=list[Item])
def list_items(status: ItemStatus | None = None, sort: str = "created_at") -> list[Item]:
    newest_first = sort.startswith("-")
    field = sort.lstrip("-")
    if field != "created_at":
        raise HTTPException(status_code=422, detail="Сортувати можна лише за created_at")
    items = storage.list_all()
    if status is not None:
        items = [item for item in items if item.status == status]
    return sorted(items, key=lambda item: item.created_at, reverse=newest_first)


@app.post("/items", response_model=Item, status_code=201)
def create_item(payload: ItemCreate) -> Item:
    try:
        item = storage.add(payload)
    except QueueFullError:
        raise HTTPException(status_code=507, detail="Черга заповнена") from None
    print(f"Створено запис {item.id}")
    return item


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int) -> Item:
    item = storage.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Запис не знайдено")
    return item


@app.patch("/items/{item_id}", response_model=Item)
def update_item(item_id: int, payload: ItemUpdate) -> Item:
    """Змінити тему, подробиці або статус запису. Не передані поля лишаються."""
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    item = storage.update(item_id, changes)
    if item is None:
        raise HTTPException(status_code=404, detail="Запис не знайдено")
    print(f"Оновлено запис {item_id}: {', '.join(changes) or 'без змін'}")
    return item


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int) -> Response:
    """Вийти з черги: запис зникає зі списку."""
    if not storage.remove(item_id):
        raise HTTPException(status_code=404, detail="Запис не знайдено")
    print(f"Видалено запис {item_id}")
    return Response(status_code=204)
