"""HTTP-шар сервісу: ендпойнти черги на консультацію і нічого зайвого."""

import logging
import secrets
import time

from fastapi import FastAPI, HTTPException, Query, Request, Response

from app import __version__
from app.config import settings
from app.models import Item, ItemCreate, ItemStatus, ItemUpdate
from app.observability import level_for, log_event, metrics, request_id_var
from app.reports import router as reports_router
from app.storage import QueueFullError, storage
from app.summary import router as summary_router

app = FastAPI(title=settings.app_name, version=__version__, lifespan=settings.lifespan)

log_event("service.start", app=settings.app_name, env=settings.app_env, version=__version__)
app.include_router(summary_router)
app.include_router(reports_router)


@app.middleware("http")
async def observe(request: Request, call_next):
    """Один рядок JSON на запит, лічильники і заголовок X-Request-ID.

    `call_next` у try навмисно: падіння всередині ендпойнта інакше пролетить
    повз рядок логу і лічильники, і доступність лишиться стовідсотковою саме
    тоді, коли сервіс віддає 500.
    """
    request_id = secrets.token_hex(8)
    token = request_id_var.set(request_id)
    started = time.perf_counter()
    fields = {"method": request.method, "path": request.url.path}
    try:
        try:
            response = await call_next(request)
        except Exception as error:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            metrics.record(500, duration_ms)
            log_event(
                "request",
                logging.ERROR,
                **fields,
                status=500,
                duration_ms=duration_ms,
                error=type(error).__name__,
            )
            raise
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        metrics.record(response.status_code, duration_ms)
        log_event(
            "request",
            level_for(response.status_code),
            **fields,
            status=response.status_code,
            duration_ms=duration_ms,
        )
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        request_id_var.reset(token)


@app.get("/health")
def health() -> dict[str, str]:
    """Проста перевірка живості. Потрібна пайплайну і моніторингу."""
    return {"status": "ok", "version": __version__}


@app.get("/metrics")
def read_metrics() -> dict[str, object]:
    """Лічильники запитів з моменту старту процесу. Запит на /metrics потрапляє
    в лічильники після своєї відповіді, тому сам себе не бачить."""
    return metrics.snapshot()


# Сторінка черги: скільки записів за замовчуванням і найбільше за один запит.
DEFAULT_PAGE = 20
MAX_PAGE = 100


@app.get("/items", response_model=list[Item])
def list_items(
    response: Response,
    status: ItemStatus | None = None,
    sort: str = "created_at",
    limit: int = Query(DEFAULT_PAGE, ge=1),
    offset: int = Query(0, ge=0),
) -> list[Item]:
    """Сторінка черги. Скільки всього записів (після фільтра) у X-Total-Count;
    limit більший за MAX_PAGE обрізається до MAX_PAGE."""
    newest_first = sort.startswith("-")
    field = sort.lstrip("-")
    if field != "created_at":
        raise HTTPException(status_code=422, detail="Сортувати можна лише за created_at")
    items = storage.list_all()
    if status is not None:
        items = [item for item in items if item.status == status]
    items = sorted(items, key=lambda item: item.created_at, reverse=newest_first)
    response.headers["X-Total-Count"] = str(len(items))
    return items[offset : offset + min(limit, MAX_PAGE)]


@app.post("/items", response_model=Item, status_code=201)
def create_item(payload: ItemCreate) -> Item:
    try:
        item = storage.add(payload)
    except QueueFullError:
        raise HTTPException(status_code=507, detail="Черга заповнена") from None
    log_event("item.created", item_id=item.id)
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
    log_event("item.updated", item_id=item_id, changed=sorted(changes))
    return item


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int) -> Response:
    """Вийти з черги: запис зникає зі списку."""
    if not storage.remove(item_id):
        raise HTTPException(status_code=404, detail="Запис не знайдено")
    log_event("item.deleted", item_id=item_id)
    return Response(status_code=204)
