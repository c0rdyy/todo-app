"""Эндпоинт проверки работоспособности сервиса."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["Служебное"])


class HealthResponse(BaseModel):
    """Ответ проверки работоспособности."""

    status: Literal["ok"] = "ok"


@router.get("/health", summary="Проверка работоспособности")
async def health() -> HealthResponse:
    """Сообщить, что сервис запущен и отвечает на запросы.

    Returns:
        Ответ со статусом ``ok``.
    """
    return HealthResponse()
