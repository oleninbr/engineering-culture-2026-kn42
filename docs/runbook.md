# Runbook

Сервіс черги на консультацію. Тут лише команди й очікуваний вивід; пояснення
в README. Порт 8000, образ `ghcr.io/oleninbr/engineering-culture-2026-kn42`.

## Як запустити

З релізу, у фоні, з ім'ям контейнера `queue` (на нього посилаються команди
нижче):

```bash
docker run --rm -d -p 8000:8000 --name queue -e APP_ENV=production ghcr.io/oleninbr/engineering-culture-2026-kn42:v0.1.1
```

Локально з коду (спершу `.env` з `APP_ENV=local`):

```bash
test -f .env || cp .env.example .env; sed -i 's/^APP_ENV=$/APP_ENV=local/' .env; make run
```

Контейнер одразу зник і в `docker logs queue` немає нічого: запустіть без `-d`,
причина буде в терміналі. `RuntimeError: Змінна оточення APP_ENV не задана`
означає, що забули `-e APP_ENV=...`.

## Як перевірити, що сервіс живий

```bash
curl -s -m 5 http://127.0.0.1:8000/health; echo " exit $?"
```

```
{"status":"ok","version":"0.1.1"} exit 0
```

`exit 7` означає, що на порту ніхто не слухає: дивіться, чи контейнер живий.
Те саме одним кодом виходу (0 живий, 1 не 200, 2 не відповідає):

```bash
python3 tools/healthcheck.py http://127.0.0.1:8000; echo "exit $?"
```

Стан сервісу числами з моменту старту: скільки запитів, скільки 5xx, розбивка
за кодами, p95 тривалості в мілісекундах.

```bash
curl -s http://127.0.0.1:8000/metrics
```

```
{"requests_total":580,"errors_total":0,"status_codes":{"200":293,"201":123,"404":98,"422":66},"duration_ms_p95":2.67,"duration_window":580}
```

```bash
docker ps --filter name=queue --format "{{.Names}} {{.Status}} {{.Image}}"
```

## Де логи

У stdout сервісу, один рядок JSON на подію: `docker logs queue` для
контейнера, термінал або файл для `make run > service.log 2>&1`. Кожен запит
дає рядок `"event": "request"` з полями `ts` (UTC), `level`, `request_id`,
`method`, `path`, `status`, `duration_ms`; `level` це `warning` від 400 і
`error` від 500. Події ендпойнтів (`item.created`, `item.updated`,
`item.deleted`) несуть той самий `request_id`, що й рядок запиту. Клієнт бачить
`request_id` у заголовку `X-Request-ID`.

Усі 5xx з причиною (поле `error` це клас винятку):

```bash
docker logs queue 2>&1 | grep '"level": "error"'
```

Усе про один запит за `request_id` зі скарги:

```bash
grep '"request_id": "38702d07e19da28d"' service.log
```

Без JSON лише кілька рядків uvicorn на старті і зупинці.

## Сервіс віддає 500

Ознака: `errors_total` у `/metrics` більший за нуль або росте. `/health` при
цьому може відповідати 200: він не торкається решти ендпойнтів.

```bash
curl -s http://127.0.0.1:8000/metrics
```

Які запити падають, з якою причиною і відколи (поле `error` це клас
винятку; трасування лежить нижче в тому самому лозі):

```bash
grep '"status": 500' service.log | head -3; grep -c '"status": 500' service.log
```

Першим ділом прибрати зміну, яка це принесла, а не лагодити на місці:
знайти останнє злиття і відкотити його гілкою через pull request.

```bash
git log --oneline -5 main
git switch -c fix/revert-last main && git revert --no-edit <хеш злиття>
```

Якщо злиття вже в релізі, спершу запустити попередній тег, як у розділі
нижче. Після відновлення `tools/healthcheck.py` і `python3 tools/load.py
--seconds 120` без рядка `500`. Приклад розбору:
[постмортем 2026-12-19](postmortems/2026-12-19-items-500-after-window-rotation.md).

## Як відкотити реліз

Повний розбір відкату 0.1.1 на 0.1.0 з часом і виводом: [rollback.md](rollback.md).
Відкат починається з цього: зупинити поточну версію і запустити попередній тег.

```bash
docker stop queue; docker run --rm -d -p 8000:8000 --name queue ghcr.io/oleninbr/engineering-culture-2026-kn42:v0.1.0 && sleep 3 && curl -s http://127.0.0.1:8000/health
```

Очікувано `{"status":"ok","version":"0.1.0"}`. Теги релізів: `git tag`.
