"""Сховище записів.

Дані живуть у пам'яті процесу і зникають після перезапуску. Для стартового
сервісу цього достатньо. Якщо ви візьмете з беклогу фічу, якій потрібне
справжнє сховище, замініть цей клас, а не розтягуйте роботу з даними по
всьому коду.
"""

from datetime import UTC, datetime

from app.archive import window
from app.models import Item, ItemCreate

# Скільки записів одночасно тримає черга. Записи живуть у пам'яті процесу, тож
# без межі потік POST /items вичерпує її (A06:2025, docs/security.md).
MAX_ITEMS = 1000


class QueueFullError(Exception):
    """У черзі вже MAX_ITEMS записів."""


class ItemStorage:
    def __init__(self) -> None:
        self._items: dict[int, Item] = {}
        self._next_id = 1
        self.max_items = MAX_ITEMS

    def add(self, payload: ItemCreate) -> Item:
        if len(self._items) >= self.max_items:
            raise QueueFullError
        item = Item(
            id=self._next_id,
            created_at=datetime.now(UTC),
            **payload.model_dump(),
        )
        self._items[item.id] = item
        self._next_id += 1
        return item

    def list_all(self) -> list[Item]:
        items = list(self._items.values())
        window.observe(len(items))
        return items

    def get(self, item_id: int) -> Item | None:
        return self._items.get(item_id)

    def update(self, item_id: int, changes: dict) -> Item | None:
        """Міняє передані поля запису. None, якщо такого запису немає."""
        item = self._items.get(item_id)
        if item is None:
            return None
        updated = item.model_copy(update=changes)
        self._items[item_id] = updated
        return updated

    def remove(self, item_id: int) -> bool:
        """Прибирає запис. False, якщо такого запису немає."""
        return self._items.pop(item_id, None) is not None

    def clear(self) -> None:
        self._items.clear()
        self._next_id = 1


storage = ItemStorage()
