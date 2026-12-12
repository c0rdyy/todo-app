"""Точка сборки FastAPI-приложения.

Запуск: ``uvicorn --factory todo_api.main:create_app``.
"""

from fastapi import FastAPI

from todo_api import __version__
from todo_api.api.router import api_router
from todo_api.core.config import Settings, get_settings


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
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        docs_url=f"{settings.api_prefix}/docs",
        redoc_url=None,
        openapi_url=f"{settings.api_prefix}/openapi.json",
    )
    app.include_router(api_router, prefix=settings.api_prefix)
    return app
