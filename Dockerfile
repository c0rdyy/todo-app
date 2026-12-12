# syntax=docker/dockerfile:1
#
# Один образ отдаёт и API, и собранный фронтенд.
# Сборка: docker build -t todo-app .   Запуск всего вместе: docker compose up --build

# --- Этап 1. Сборка фронтенда -------------------------------------------------
FROM node:22-alpine AS frontend
WORKDIR /build/frontend

# Сначала только манифесты, чтобы слой с зависимостями кешировался,
# пока не меняется package-lock.json.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY frontend/ ./
RUN npm run build


# --- Этап 2. Зависимости бэкенда ----------------------------------------------
FROM python:3.13-slim AS backend-build
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
RUN pip install --no-cache-dir uv==0.11.32
WORKDIR /build/backend

COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Пакет ставится обычной установкой, а не editable, чтобы в итоговый
# образ хватило скопировать одно виртуальное окружение.
COPY backend/ ./
RUN uv sync --frozen --no-dev --no-editable


# --- Этап 3. Итоговый образ ---------------------------------------------------
FROM python:3.13-slim AS runtime
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STATIC_DIR=/app/static \
    PORT=8000

RUN useradd --system --uid 10001 --home-dir /app --shell /usr/sbin/nologin app
WORKDIR /app

COPY --from=backend-build /opt/venv /opt/venv
COPY backend/alembic.ini ./
COPY backend/migrations ./migrations
COPY --from=frontend /build/frontend/dist ./static
COPY --chmod=755 docker/entrypoint.sh /usr/local/bin/entrypoint

USER app
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/health', timeout=2)"]

ENTRYPOINT ["entrypoint"]
