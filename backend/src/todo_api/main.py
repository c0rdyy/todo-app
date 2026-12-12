"""Точка сборки FastAPI-приложения.

Запуск: ``uvicorn --factory todo_api.main:create_app``.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from todo_api import __version__
from todo_api.api.errors import register_exception_handlers
from todo_api.api.router import api_router
from todo_api.core.config import Settings, get_settings
from todo_api.core.security import PasswordHasher
from todo_api.db.session import create_engine, create_session_factory
from todo_api.web import mount_frontend


def create_app(settings: Settings | None = None) -> FastAPI:
    """Создать и настроить экземпляр приложения.

    Фабрика нужна, чтобы тесты могли собирать приложение с собственными
    настройками, не трогая глобальное состояние.

    Args:
        settings: Настройки приложения. Если не переданы, читаются
            из окружения.

    Returns:
        Готовое к запуску приложение FastAPI.
    """
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Открыть пул соединений при старте и закрыть при остановке."""
        engine = create_engine(settings)
        app.state.session_factory = create_session_factory(engine)
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        docs_url=f"{settings.api_prefix}/docs",
        redoc_url=None,
        openapi_url=f"{settings.api_prefix}/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.password_hasher = PasswordHasher()
    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)
    if settings.static_dir is not None:
        mount_frontend(app, settings.static_dir, settings.api_prefix)
    return app
