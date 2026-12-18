"""Структуровані логи і лічильники запитів.

Один запит дає один рядок JSON у stdout. `request_id` живе в contextvar, тому
події, які ендпойнт пише під час запиту (`item.created` тощо), отримують той
самий `request_id`, що й рядок `request`, і зв'язуються з ним одним `grep`.

Лічильники живуть у пам'яті процесу і після перезапуску починаються з нуля.
"""

import json
import logging
import math
import sys
import threading
from collections import Counter, deque
from contextvars import ContextVar
from datetime import UTC, datetime

LOGGER_NAME = "app"

# Скільки останніх тривалостей тримаємо для p95. Без межі список росте з
# кожним запитом, і лічильник сам стає витоком пам'яті (див. ADR 0003).
DURATION_WINDOW = 10_000

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


class JsonFormatter(logging.Formatter):
    """Запис логу як один рядок JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname.lower(),
            "event": record.getMessage(),
        }
        request_id = request_id_var.get()
        if request_id is not None:
            payload["request_id"] = request_id
        payload.update(getattr(record, "fields", {}))
        if record.exc_info:
            payload["traceback"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def get_logger() -> logging.Logger:
    """Логер сервісу: JSON у stdout, окремо від логерів uvicorn."""
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def log_event(event: str, level: int = logging.INFO, **fields: object) -> None:
    get_logger().log(level, event, extra={"fields": fields})


def level_for(status: int) -> int:
    """info до 400, warning від 400, error від 500."""
    if status >= 500:
        return logging.ERROR
    if status >= 400:
        return logging.WARNING
    return logging.INFO


class Metrics:
    """Лічильники запитів для GET /metrics."""

    def __init__(self, window: int = DURATION_WINDOW) -> None:
        self._lock = threading.Lock()
        self._window = window
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._requests = 0
            self._errors = 0
            self._codes: Counter[str] = Counter()
            self._durations: deque[float] = deque(maxlen=self._window)

    def record(self, status: int, duration_ms: float) -> None:
        with self._lock:
            self._requests += 1
            if status >= 500:
                self._errors += 1
            self._codes[str(status)] += 1
            self._durations.append(duration_ms)

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            durations = sorted(self._durations)
            return {
                "requests_total": self._requests,
                "errors_total": self._errors,
                "status_codes": dict(sorted(self._codes.items())),
                "duration_ms_p95": percentile(durations, 95),
                "duration_window": len(durations),
            }


def percentile(ordered: list[float], rank: int) -> float:
    """Значення, нижче або рівне якому лягли rank відсотків (nearest-rank)."""
    if not ordered:
        return 0.0
    index = max(math.ceil(rank / 100 * len(ordered)) - 1, 0)
    return round(ordered[index], 2)


metrics = Metrics()
