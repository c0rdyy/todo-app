# 04. Архитектура: схема БД, API, стек

> Этап 4. Опирается на `02-*.md` и `03-requirements.md`.
> Статус: **принято** (2026-12-12). Дата: 2026-12-12.

## 1. Общая схема

```
Браузер ──HTTP──▶ один контейнер приложения (uvicorn + FastAPI)
                    ├── /api/*   JSON API
                    └── /*       собранный React (index.html + статика)
                              │
                              ▼ asyncpg
                         PostgreSQL
```

Фронтенд и API живут на одном домене (`02-deploy.md`), поэтому cookie
с JWT работает без CORS. При локальной разработке Vite проксирует `/api`
на `localhost:8000`, и для браузера это тоже один источник.

## 2. Стек

| Часть | Выбор | Почему |
|-------|-------|--------|
| Язык | Python 3.13 | актуальная стабильная версия |
| Пакеты | uv, `uv.lock` | требование, быстрые воспроизводимые сборки |
| Веб | FastAPI, uvicorn | требование |
| ORM | SQLAlchemy 2.0 async + asyncpg | типизированные модели `Mapped[...]`, дружит с mypy |
| Миграции | Alembic | схема только через миграции (TR-03) |
| Настройки | pydantic-settings | валидация переменных окружения |
| Пароли | pwdlib[argon2] | Argon2id (`02-auth.md`) |
| Токены | PyJWT | JWT HS256 |
| Качество | mypy --strict, ruff, pytest, pytest-asyncio, httpx | TR-06, TR-08 |
| Фронтенд | React 19, TypeScript strict, Vite | `02-scope-decisions.md` |
| Данные на клиенте | TanStack Query | кеш, оптимистичные обновления, откат при ошибке |
| Маршруты | React Router | экраны входа, регистрации и списка |
| Перетаскивание | dnd-kit | поддерживает управление с клавиатуры (US-13) |
| Стили | CSS Modules и CSS-переменные | без UI-библиотек, аккуратно и легко |
| Тесты фронта | Vitest, Testing Library | TR-14 |
| Инфраструктура | Docker, docker compose, GitHub Actions, Render | TR-15–17 |

## 3. Схема базы данных

### `users`

| Колонка | Тип | Ограничения |
|---------|-----|-------------|
| `id` | `BIGINT` | PK, identity |
| `email` | `VARCHAR(320)` | NOT NULL, UNIQUE, хранится в нижнем регистре |
| `password_hash` | `VARCHAR(255)` | NOT NULL |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, по умолчанию `now()` |

### `tasks`

| Колонка | Тип | Ограничения |
|---------|-----|-------------|
| `id` | `BIGINT` | PK, identity |
| `user_id` | `BIGINT` | NOT NULL, FK → `users.id`, `ON DELETE CASCADE` |
| `title` | `VARCHAR(500)` | NOT NULL, `CHECK (length(trim(title)) > 0)` |
| `is_completed` | `BOOLEAN` | NOT NULL, по умолчанию `false` |
| `position` | `INTEGER` | NOT NULL, порядок внутри списка пользователя |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, по умолчанию `now()` |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL, обновляется при изменении |

Индекс `ix_tasks_user_id_position (user_id, position)` обслуживает главный
запрос «задачи пользователя по порядку».

**Как хранится порядок.** Новая задача получает `position = max + 1`.
При перетаскивании клиент отправляет полный список id в новом порядке,
сервер в одной транзакции проставляет позиции 0…n−1. Для списков
в десятки задач это проще и надёжнее дробных позиций. Уникального
ограничения на `(user_id, position)` нет намеренно: при перестановке
оно мешало бы промежуточным состояниям внутри транзакции.

## 4. Дизайн API

Префикс `/api/v1`, формат JSON, документация на `/api/docs`.
Все эндпоинты задач требуют входа, иначе 401.

### Авторизация

| Метод | Путь | Тело | Ответ |
|-------|------|------|-------|
| POST | `/auth/register` | `{email, password}` | 201 `User`, ставит cookie; 409 если email занят |
| POST | `/auth/login` | `{email, password}` | 200 `User`, ставит cookie; 401 при ошибке |
| POST | `/auth/logout` | — | 204, удаляет cookie |
| GET | `/auth/me` | — | 200 `User` или 401 |

### Задачи

| Метод | Путь | Тело | Ответ |
|-------|------|------|-------|
| GET | `/tasks` | — | 200 `Task[]` по `position` |
| POST | `/tasks` | `{title}` | 201 `Task` |
| PATCH | `/tasks/{id}` | `{title?, is_completed?}` | 200 `Task`; 404 если не найдена или чужая |
| DELETE | `/tasks/{id}` | — | 204; 404 |
| DELETE | `/tasks/completed` | — | 200 `{deleted_count}` |
| PUT | `/tasks/order` | `{task_ids: int[]}` | 200 `Task[]`; 422 если набор id не совпадает со списком пользователя |

Служебное: `GET /api/health` отвечает `{"status": "ok"}` после проверки
соединения с БД.

### Модели ответа

```jsonc
// User
{ "id": 1, "email": "artem@example.com", "created_at": "2026-12-12T13:00:00Z" }

// Task
{ "id": 7, "title": "Купить молоко", "is_completed": false, "position": 0,
  "created_at": "...", "updated_at": "..." }
```

### Единый формат ошибок

```json
{ "error": { "code": "task_not_found", "message": "Задача не найдена", "details": null } }
```

`code` стабилен и нужен клиенту, `message` на русском показывается
пользователю. Ошибки валидации FastAPI (422) приводятся к тому же формату,
а список полей кладётся в `details`.

**Фильтры считаются на клиенте.** Список одного пользователя небольшой,
а счётчику и так нужны все задачи. Параметр фильтра на сервере не добавляем,
пока в нём нет нужды.

## 5. Устройство бэкенда

```
backend/
├── pyproject.toml, uv.lock, alembic.ini
├── migrations/                 # Alembic, версии схемы
├── src/todo_api/
│   ├── main.py                 # create_app(): сборка приложения
│   ├── core/
│   │   ├── config.py           # Settings (pydantic-settings)
│   │   ├── security.py         # хеширование паролей, выпуск и проверка JWT
│   │   └── exceptions.py       # доменные исключения (NotFound, Conflict…)
│   ├── db/
│   │   ├── base.py             # DeclarativeBase, общие колонки
│   │   └── session.py          # движок, фабрика сессий
│   ├── models/                 # User, Task (SQLAlchemy)
│   ├── schemas/                # Pydantic: запросы и ответы
│   ├── repositories/           # доступ к данным, только SQL
│   ├── services/               # бизнес-правила, границы транзакций
│   ├── api/
│   │   ├── deps.py             # Depends: сессия, текущий пользователь, сервисы
│   │   ├── errors.py           # обработчики исключений → единый формат
│   │   └── v1/                 # роутеры auth, tasks, health
│   └── web.py                  # раздача собранного фронтенда и SPA-fallback
└── tests/
    ├── unit/                   # настройки и безопасность без БД
    ├── services/               # сервисы с поддельными репозиториями
    ├── repositories/           # запросы к настоящему PostgreSQL
    ├── db/                     # схема после миграций
    ├── api/                    # httpx.AsyncClient против приложения и PostgreSQL
    └── fakes/                  # хранилище задач в памяти для тестов сервисов
```

**Правила слоёв.**

- Роутер разбирает HTTP, вызывает сервис и превращает результат в схему
  ответа. В нём нет SQL и бизнес-правил.
- Сервис знает правила («пустой текст запрещён», «чужая задача не найдена»),
  управляет транзакцией (`commit`) и бросает доменные исключения. Про HTTP
  он не знает.
- Репозиторий выполняет запросы и возвращает модели. Он не делает `commit`.
- Зависимости собираются через `Depends`, поэтому в тестах любой слой
  подменяется через `app.dependency_overrides`.
- Доменные исключения переводятся в HTTP-ответы в одном месте, в `api/errors.py`.

**Тесты.** Тесты API идут на настоящем PostgreSQL (`TEST_DATABASE_URL`):
локально это контейнер из docker compose, в CI сервис GitHub Actions.
Каждый тест работает внутри транзакции, которая откатывается в конце,
поэтому тесты не мешают друг другу и идут быстро. Юнит-тесты сервисов
не требуют БД.

## 6. Устройство фронтенда

```
frontend/src/
├── api/            # client.ts (fetch, разбор ошибок), auth.ts, tasks.ts, types.ts
├── features/
│   ├── auth/       # session.ts (хуки сессии), RequireAuth и GuestOnly,
│   │               # AuthForm, LoginPage, RegisterPage
│   └── tasks/      # queries.ts (useTasks, useTaskMutations), filters.ts,
│                   # counter.ts, order.ts, TasksPage, NewTaskForm, TaskList,
│                   # TaskItem, TasksToolbar
├── components/     # AppLayout (шапка и выход), FullPageMessage
├── lib/            # queryClient.ts, plural.ts (склонение)
├── styles/         # tokens.css (переменные и тёмная тема), global.css
└── test/           # фальшивый API, бэкенд задач в памяти, renderApp
```

- Компоненты не вызывают `fetch`, только хуки поверх модуля `api/` (TR-11).
- Изменения задач оптимистичные: интерфейс обновляется сразу, при ошибке
  TanStack Query откатывает кеш и показывает сообщение.
- Ответ 401 от любого запроса сбрасывает пользователя и ведёт на экран входа.

## 7. Конфигурация

| Переменная | Пример | Назначение |
|------------|--------|-----------|
| `DATABASE_URL` | `postgresql+asyncpg://todo:todo@db:5432/todo` | подключение к БД |
| `JWT_SECRET` | случайная строка ≥ 32 символов | подпись токенов |
| `JWT_TTL_DAYS` | `7` | срок жизни сессии |
| `COOKIE_SECURE` | `true` на Render, `false` локально | флаг `Secure` у cookie |
| `ENVIRONMENT` | `local` / `production` | режим работы |

## 8. Сборка и развёртывание

- **Dockerfile** многоэтапный. Этап `frontend` на Node собирает статику,
  этап `backend` на `python:3.13-slim` ставит зависимости через `uv sync
  --frozen --no-dev` и копирует статику. Процесс запускается
  не от root.
- **Старт контейнера**: `alembic upgrade head`, затем `uvicorn`.
- **docker-compose.yml**: `db` (postgres:16 с healthcheck) и `app`,
  который ждёт готовности базы.
- **render.yaml**: веб-сервис из Dockerfile и бесплатная база,
  `DATABASE_URL` подставляется из базы, `JWT_SECRET` генерирует Render.
- **CI**: два задания, `backend` (ruff, mypy, pytest с сервисом PostgreSQL)
  и `frontend` (eslint, tsc, vitest, build).

## 9. Ключевые решения кратко

1. Один контейнер для API и фронтенда, чтобы был один домен и простая cookie.
2. Асинхронный SQLAlchemy с репозиториями и сервисами, чтобы слои
   тестировались по отдельности.
3. JWT в HttpOnly cookie вместо localStorage, чтобы токен не был доступен
   из JavaScript.
4. Порядок задач через перезапись позиций целиком, это просто и надёжно
   для небольших списков.
5. Тесты API на настоящем PostgreSQL, чтобы не ловить расхождения SQLite
   и Postgres.
