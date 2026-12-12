# Відкат 0.1.1 на 0.1.0

Репетиція відкату 2026-12-12 у GitHub Codespaces (Docker 29.10.1). Образи
беруться з реєстру, а не з локальної збірки.

## Що сталось

Версію 0.1.1 запустили тією самою командою, що й 0.1.0, змінивши лише тег:

```bash
date +%H:%M:%S; docker run --rm -p 8000:8000 ghcr.io/oleninbr/engineering-culture-2026-kn42:v0.1.1
```

Контейнер завершився за кілька секунд. Останні рядки логу дослівно:

```
14:28:57
Status: Downloaded newer image for ghcr.io/oleninbr/engineering-culture-2026-kn42:v0.1.1
Стартує Starter Service, оточення 
INFO:     Started server process [1]
INFO:     Waiting for application startup.
ERROR:    Traceback (most recent call last):
  File "/usr/local/lib/python3.12/site-packages/starlette/routing.py", line 661, in lifespan
    async with self.lifespan_context(app) as maybe_state:
               ^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/contextlib.py", line 210, in __aenter__
    return await anext(self.gen)
           ^^^^^^^^^^^^^^^^^^^^^
  File "/app/src/app/config.py", line 42, in lifespan
    raise RuntimeError(
RuntimeError: Змінна оточення APP_ENV не задана. Сервіс не стартує без неї: задайте APP_ENV в оточенні контейнера, наприклад APP_ENV=local.

ERROR:    Application startup failed. Exiting.
```

Процес стартував, застосунок почав підніматись і впав на перевірці оточення.
CI на цій версії був зеленим: тести імпортують застосунок, але не піднімають
сервер, тому перевірку на старті не проходять.

## Як зрозуміли

Причину назвав один рядок логу:

```
RuntimeError: Змінна оточення APP_ENV не задана. Сервіс не стартує без неї: задайте APP_ENV в оточенні контейнера, наприклад APP_ENV=local.
```

Він стоїть останнім перед `Application startup failed`, тож на те, щоб
зрозуміти, чого бракує, пішли лічені секунди після падіння: шукати по коду не
довелось. Окремо цей час не засікали.

## Що зробили

Спершу повернули робочу версію, розбирались потім. Відкат це запуск
попереднього тега, у фоні, щоб у тому самому терміналі перевірити `/health`:

```bash
docker run --rm -d -p 8000:8000 --name queue ghcr.io/oleninbr/engineering-culture-2026-kn42:v0.1.0 && sleep 3 && curl -s http://127.0.0.1:8000/health; echo; date +%H:%M:%S
```

```
Status: Downloaded newer image for ghcr.io/oleninbr/engineering-culture-2026-kn42:v0.1.0
fffdbfbf0937b54a5035ff73c06ed856383dffa75a197857c2390bd745a82e3b
{"status":"ok","version":"0.1.0"}
14:31:57
```

Від першого запуску 0.1.1 (14:28:57) до зеленого `/health` на 0.1.0
(14:31:57) минуло 3 хвилини. Більшу частину цього часу забрало завантаження
образів з реєстру: на цій машині їх ще не було.

## Що далі

Образ 0.1.1 цілий, бракувало конфігурації. Той самий образ піднімається, якщо
передати `APP_ENV`:

```bash
docker stop queue && docker run --rm -d -p 8000:8000 -e APP_ENV=production --name queue ghcr.io/oleninbr/engineering-culture-2026-kn42:v0.1.1 && sleep 3 && curl -s http://127.0.0.1:8000/health; echo; docker stop queue
```

```
queue
9e1e49e11571d9358902b763ce7cf94a1b57cf9309e184158a162fd35ad49d30
{"status":"ok","version":"0.1.1"}
queue
```

Змінився не артефакт, а конфігурація: реліз це образ плюс оточення. Тому в
README тепер стоїть команда запуску 0.1.1 з `-e APP_ENV=production`, перевірена
вище.

## Що зробили б інакше

- CI був зелений. Тести не піднімають сервер, тож падіння на старті ніхто не побачив до запуску образу. У CI можна було б додати крок, який запускає контейнер і робить `curl /health`.
- Release notes. У CHANGELOG 0.1.1 зміна стоїть у розділі `Changed`. Але для того, хто оновлюється, вона ламає запуск, і в нотатках її можна було б винести першим рядком: «перед оновленням задайте `APP_ENV`».
- SemVer. Вийшла версія 0.1.1 (PATCH), хоча запуск без змінної перестав працювати. Чи не мала це бути 0.2.0?
- Звідки 3 хвилини. Більшість часу пішла на завантаження образів, бо на машині їх ще не було. Якщо тримати попередній образ локально, відкат займе секунди.
