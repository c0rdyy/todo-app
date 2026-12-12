"""Эндпоинт проверки работоспособности сервиса."""

import logging
from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from todo_api.api.deps import SessionDep

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Служебное"])


class HealthResponse(BaseModel):
    """Ответ проверки работоспособности.

    Attributes:
        status: ``ok``, если сервис и база данных доступны, иначе ``error``.
        database: Состояние соединения с базой данных.
    """

    status: Literal["ok", "error"]
    database: Literal["ok", "unavailable"]


@router.get(
    "/health",
    summary="Проверка работоспособности",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthResponse}},
)
async def health(session: SessionDep, response: Response) -> HealthResponse:
    """Проверить, что сервис запущен и база данных отвечает.

    Args:
        session: Сессия базы данных.
        response: Ответ, у которого меняется код при недоступной базе.

    Returns:
        200 со статусом ``ok`` или 503, если база данных недоступна.
    """
    try:
        await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        logger.exception("База данных недоступна")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="error", database="unavailable")
    return HealthResponse(status="ok", database="ok")
