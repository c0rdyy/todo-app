"""Создание движка базы данных и фабрики сессий."""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from todo_api.core.config import Settings


def create_engine(settings: Settings) -> AsyncEngine:
    """Создать асинхронный движок SQLAlchemy.

    Args:
        settings: Настройки приложения со строкой подключения.

    Returns:
        Движок с пулом соединений к PostgreSQL.
    """
    return create_async_engine(
        settings.database_url,
        echo=settings.database_echo,
        pool_pre_ping=True,
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Создать фабрику сессий, привязанную к движку.

    ``expire_on_commit=False`` оставляет объекты доступными после ``commit``,
    иначе обращение к их полям вне сессии вызвало бы новый запрос.

    Args:
        engine: Движок базы данных.

    Returns:
        Фабрика асинхронных сессий.
    """
    return async_sessionmaker(engine, expire_on_commit=False)
