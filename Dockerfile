# Образ сервісу черги. Збирається `make build`, у реліз іде з тега через release.yml.

FROM python:3.12-slim

WORKDIR /app

# Конфігурація приходить зі змінних оточення, а не з .env: в образ копіюються лише
# requirements.txt і src/, тож .env із секретами туди не потрапляє. Тут задано лише
# те, без чого образ не працює: PYTHONPATH, бо код лежить у src/app і пакет не
# встановлюється, і APP_HOST=0.0.0.0, бо 127.0.0.1 у контейнері недосяжний ззовні.
# Перші дві змінні вимикають байткод і буферизацію, щоб логи виходили одразу.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    APP_HOST=0.0.0.0

# Залежності окремим шаром і раніше за код: поки requirements.txt не змінюється,
# Docker бере цей шар з кешу, і зміна коду перезбирає лише останній шар.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

# Процес працює від звичайного користувача з uid 1000, а не від root: якщо сервіс
# зламають, зловмисник не отримає прав адміністратора в контейнері.
RUN useradd --create-home --uid 1000 app && chown -R app:app /app
USER app

# Той самий запуск, що й `make run`: хост і порт беруться зі змінних оточення.
EXPOSE 8000
CMD ["python", "-m", "app"]
