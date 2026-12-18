#!/usr/bin/env python3
"""Перевірка живості сервісу: стукає в /health і виходить з кодом.

    python3 tools/healthcheck.py http://127.0.0.1:8000

0 якщо /health відповів 200, 1 якщо відповів іншим кодом, 2 якщо не відповів
зовсім (нікого на порту, таймаут, не та адреса). Шлях /health дописується сам.
Лише стандартна бібліотека, щоб скрипт ішов на будь-якій машині з Python.
"""

import sys
import urllib.error
import urllib.request

DEFAULT_URL = "http://127.0.0.1:8000"
# Перевірка, яка висить вічно, гірша за її відсутність.
TIMEOUT_SECONDS = 3.0


def check(base: str, timeout: float = TIMEOUT_SECONDS) -> tuple[int, str]:
    url = base.rstrip("/") + "/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        reason = getattr(error, "reason", error)
        return 2, f"FAIL {url}: не відповідає ({reason})"
    if status == 200:
        return 0, f"OK {url}: 200"
    return 1, f"FAIL {url}: {status}"


def main(argv: list[str]) -> int:
    base = argv[1] if len(argv) > 1 else DEFAULT_URL
    code, message = check(base)
    print(message, file=sys.stdout if code == 0 else sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
