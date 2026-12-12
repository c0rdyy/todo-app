"""Зависимости FastAPI, общие для роутеров."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Открыть сессию базы данных на время одного запроса.

    Фабрика сессий создаётся при старте приложения и хранится
    в ``app.state``. Сессия закрывается после ответа, а незафиксированные
    изменения откатываются.

    Args:
        request: Текущий HTTP-запрос.

    Yields:
        Асинхронная сессия SQLAlchemy.
    """
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
