"""Звіти за записами: зведення за статусами і експорт у CSV."""

import csv
import io
from collections import Counter
from pathlib import Path

from fastapi import APIRouter, Query, Response

from app.models import Item
from app.storage import storage

router = APIRouter(prefix="/reports")

FIELDS = ("id", "title", "status", "created_at")
EXPORT_DIR = Path("exports")
# Ім'я копії: лише літери, цифри, «_» і «-», розширення .csv. Без «/», «\\» і
# «..» ім'я не може вивести запис за межі EXPORT_DIR (docs/ai-review.md, знахідка 2).
EXPORT_NAME = r"^[\w-]{1,64}\.csv$"


def _as_row(item: Item) -> list[str]:
    return [str(item.id), item.title, item.status.value, item.created_at.isoformat()]


def build_csv(items: list[Item]) -> str:
    """Збирає CSV: рядок заголовків і по рядку на запис."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(FIELDS)
    for item in items:
        writer.writerow(_as_row(item))
    return buffer.getvalue()


@router.get("/summary")
def summary() -> dict[str, int]:
    return dict(Counter(item.status.value for item in storage.list_all()))


@router.get("/export.csv")
def export_csv(filename: str = Query("items.csv", pattern=EXPORT_NAME)) -> Response:
    """Віддає CSV і лишає копію у теці експорту. Інше ім'я файла дає 422."""
    content = build_csv(storage.list_all())
    EXPORT_DIR.mkdir(exist_ok=True)
    (EXPORT_DIR / filename).write_text(content, encoding="utf-8", newline="")
    return Response(content=content, media_type="text/csv")
