# Базовий образ Codespace. Репозиторій Yarn у ньому має прострочений ключ
# підпису, і через нього `apt-get update` падає, а з ним і встановлення
# docker-in-docker. Yarn проєкту не потрібен, тому джерело просто прибираємо.
FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm

RUN find /etc/apt/sources.list.d -name '*yarn*' -delete
