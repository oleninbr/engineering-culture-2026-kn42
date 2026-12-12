# Пайплайн

`.github/workflows/ci.yml` прийшов з гілки виклику курсу `challenge/lr04` з
трьома дефектами. Усі три виправлені в pull request
https://github.com/oleninbr/engineering-culture-2026-kn42/pull/25, кожен окремим комітом.

Пайплайн має три job: `lint` і `test` обов'язкові для злиття в `main`,
`build` збирає звіт покриття `coverage-html` і злиття не блокує.

## Дефект 1. Job lint без коду репозиторію

Що було не так. У job `lint` не було кроку `actions/checkout`. Ранер
запускався в порожній папці, тому ні `Makefile`, ні `pyproject.toml` там не
було, і `make lint` не мав що перевіряти.

Як побачив. Job `lint` падав за кілька секунд ще на кроці «Поставити Python»
з повідомленням `No file ... matched to [**/requirements.txt or
**/pyproject.toml] for pip. Make sure you have checked out the target
repository`: кешу pip нема від чого рахуватись без коду. Прогін:
https://github.com/oleninbr/engineering-culture-2026-kn42/actions/runs/48978637370

Як полагодив. Додав у `lint` перший крок `uses: actions/checkout@v7`, як в
інших двох job. Після цього всі три job зелені:
https://github.com/oleninbr/engineering-culture-2026-kn42/actions/runs/48978788577

## Дефект 2. Пайплайн не запускався на pull request

Що було не так. У тригерах `on:` був лише `push` у `main`. На pull request
не запускався жоден job пайплайна, тобто перевірка відбувалась уже після
злиття, коли пізно.

Як побачив. Відкрив pull request #25 з файлами виклику: у списку перевірок були
лише «Мутанти курсу» і «Перевірка курсу», а `lint`, `test` і `build` не
з'явились. Через це в required status checks не було б чого вибрати.

Як полагодив. Додав у `on:` рядок `pull_request:`. Наступний push у гілку
запустив усі три job на pull request.

## Дефект 3. Червоні тести давали зелений job test

Що було не так. На кроці «Тести» в job `test` стояв `continue-on-error: true`.
Упалий `make test` не валив job, тож `test` був зеленим за будь-яких тестів.
Видимо нічого не ламалось, і саме тому цей дефект найнебезпечніший.

Як побачив. Навмисно зламав один тест (очікування 41 замість 40) і запушив.
Job `test` лишився зеленим, а червоним став лише `build`, бо теж ганяє тести:
https://github.com/oleninbr/engineering-culture-2026-kn42/actions/runs/48978922135

Як полагодив. Прибрав `continue-on-error: true`. З тим самим зламаним тестом
job `test` став червоним, тобто тепер він уміє падати:
https://github.com/oleninbr/engineering-culture-2026-kn42/actions/runs/48979065089
Після цього повернув тест окремим комітом.
