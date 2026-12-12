"""Общие схемы ответов API."""

from pydantic import BaseModel, Field


class ErrorBody(BaseModel):
    """Описание ошибки.

    Attributes:
        code: Стабильный машиночитаемый код, по нему клиент выбирает поведение.
        message: Сообщение для пользователя на русском.
        details: Дополнительные сведения, например ошибки по полям.
    """

    code: str = Field(examples=["task_not_found"])
    message: str = Field(examples=["Задача не найдена"])
    details: object | None = None


class ErrorResponse(BaseModel):
    """Единый формат ответа с ошибкой для всех эндпоинтов."""

    error: ErrorBody
