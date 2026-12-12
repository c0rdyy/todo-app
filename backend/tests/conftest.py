"""Общие фикстуры тестов.

Тесты работают с настоящим PostgreSQL. Адрес тестовой базы задаёт
``TEST_DATABASE_URL``, по умолчанию это база ``todo_test`` из docker compose.
Перед запуском схема пересоздаётся миграциями Alembic, а каждый тест
выполняется внутри транзакции, которая откатывается в конце.
"""

import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from todo_api.api.deps import get_session
from todo_api.core.config import Environment, Settings
from todo_api.db.session import create_engine
from todo_api.main import create_app

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TEST_DATABASE_URL = "postgresql+asyncpg://todo:todo@localhost:5432/todo_test"


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        environment=Environment.TEST,
        database_url=os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL),
    )


@pytest.fixture(scope="session")
def alembic_config(settings: Settings) -> Config:
    config = Config(BACKEND_DIR / "alembic.ini")
    config.set_main_option("sqlalchemy.url", settings.database_url)
    config.attributes["configure_logger"] = False
    return config


@pytest.fixture(scope="session")
def migrated_database(alembic_config: Config) -> Iterator[None]:
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
    yield


@pytest.fixture(scope="session")
async def engine(settings: Settings, migrated_database: None) -> AsyncIterator[AsyncEngine]:
    engine = create_engine(settings)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Сессия внутри внешней транзакции, которая откатывается после теста.

    ``join_transaction_mode="create_savepoint"`` превращает ``commit``
    в коде приложения в SAVEPOINT, поэтому сервисы можно тестировать
    как есть, а данные всё равно не переживут тест.
    """
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()


@pytest.fixture
def app(settings: Settings, db_session: AsyncSession) -> FastAPI:
    app = create_app(settings)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_get_session
    return app


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
