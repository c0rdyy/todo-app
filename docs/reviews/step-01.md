# Проверка шага 01. Каркас бэкенда

> Дата: 2026-12-12. Коммит: `325dbec`.

## Что сделано

- Проект uv в `backend/` на Python 3.13, зависимости зафиксированы в `uv.lock`.
  Основные: FastAPI, uvicorn, pydantic-settings. Для разработки: mypy, ruff,
  pytest, pytest-asyncio, httpx.
- `core/config.py` с классом `Settings` и кешируемой `get_settings()`.
- `main.py` с фабрикой `create_app()`. Глобального объекта `app` нет,
  приложение запускается через `uvicorn --factory todo_api.main:create_app`,
  поэтому импорт модуля не читает окружение и тесты собирают приложение
  со своими настройками.
- Роутер `/api/health`, документация на `/api/docs` и `/api/openapi.json`.
- Настройки ruff: стиль, импорты, bugbear, bandit, pydocstyle в стиле Google.
  mypy в режиме `strict` с плагином pydantic.
- Два теста API через `httpx.AsyncClient` и `ASGITransport`.

## Проверки

| Проверка | Результат |
|----------|-----------|
| `uv run ruff check .` | без замечаний |
| `uv run ruff format --check .` | без замечаний |
| `uv run mypy` | 12 файлов, ошибок нет |
| `uv run pytest` | 2 теста прошли |
| Ручной запуск uvicorn, `GET /api/health` | `{"status":"ok"}` |
| Ручной запуск, `GET /api/docs` | 200 |
| Докстринги у публичных функций и классов (TR-07) | есть, на русском, проверяет ruff |

## Замечания

- `/api/health` пока не проверяет базу данных. Это сделает шаг 02, как и
  записано в плане.
- В облачной среде Claude общая папка не поддерживает символические ссылки,
  поэтому виртуальное окружение лежит вне репозитория
  (`UV_PROJECT_ENVIRONMENT`). На проект это не влияет: у Артёма `uv sync`
  создаст обычную `.venv` рядом с `pyproject.toml`.

## Итог

Критерий шага выполнен, все проверки зелёные. Следующий шаг 02, база данных.
