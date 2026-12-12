#!/bin/sh
# Старт контейнера: применить миграции, затем запустить сервер.
# Миграции идемпотентны, поэтому повторный запуск ничего не ломает.
set -eu

alembic -c /app/alembic.ini upgrade head

# Render и другие хостинги стоят за прокси, поэтому доверяем заголовкам
# X-Forwarded-*: без этого приложение не узнает, что запрос пришёл по HTTPS.
exec uvicorn --factory todo_api.main:create_app \
    --host 0.0.0.0 \
    --port "${PORT}" \
    --proxy-headers \
    --forwarded-allow-ips '*'
