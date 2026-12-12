"""Перевод исключений в HTTP-ответы единого формата.

Формат описан в ``docs/04-architecture.md``::

    {"error": {"code": "...", "message": "...", "details": null}}
"""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from todo_api.core.exceptions import (
    AppError,
    AuthenticationError,
    ConflictError,
    DomainValidationError,
    NotFoundError,
)
from todo_api.schemas.common import ErrorBody, ErrorResponse

logger = logging.getLogger(__name__)

# Порядок важен: берётся первый класс, от которого унаследовано исключение.
_STATUS_BY_ERROR: tuple[tuple[type[AppError], int], ...] = (
    (NotFoundError, status.HTTP_404_NOT_FOUND),
    (ConflictError, status.HTTP_409_CONFLICT),
    (AuthenticationError, status.HTTP_401_UNAUTHORIZED),
    (DomainValidationError, status.HTTP_422_UNPROCESSABLE_CONTENT),
)

_HTTP_ERROR_CODES: dict[int, tuple[str, str]] = {
    status.HTTP_404_NOT_FOUND: ("not_found", "Ресурс не найден"),
    status.HTTP_405_METHOD_NOT_ALLOWED: ("method_not_allowed", "Метод не поддерживается"),
}

# Поля ошибок Pydantic, которые не отдаются клиенту: в ``input`` может
# оказаться пароль из тела запроса, в ``ctx`` бывают несериализуемые объекты.
_HIDDEN_VALIDATION_KEYS = frozenset({"input", "ctx", "url"})


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: object = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Собрать JSON-ответ с ошибкой в едином формате.

    Args:
        status_code: HTTP-код ответа.
        code: Машиночитаемый код ошибки.
        message: Сообщение для пользователя.
        details: Дополнительные сведения.
        headers: Дополнительные заголовки ответа.

    Returns:
        Готовый ответ.
    """
    body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=body.model_dump(), headers=headers)


def status_for(error: AppError) -> int:
    """Подобрать HTTP-код для доменного исключения.

    Args:
        error: Доменное исключение.

    Returns:
        HTTP-код, по умолчанию 400.
    """
    for error_type, status_code in _STATUS_BY_ERROR:
        if isinstance(error, error_type):
            return status_code
    return status.HTTP_400_BAD_REQUEST


async def handle_app_error(_: Request, exc: Exception) -> JSONResponse:
    """Обработать доменное исключение."""
    if not isinstance(exc, AppError):  # pragma: no cover  гарантирует регистрация
        raise exc
    return error_response(status_for(exc), exc.code, exc.message, exc.details)


async def handle_validation_error(_: Request, exc: Exception) -> JSONResponse:
    """Обработать ошибку валидации запроса (422)."""
    if not isinstance(exc, RequestValidationError):  # pragma: no cover
        raise exc
    details = [
        {key: value for key, value in error.items() if key not in _HIDDEN_VALIDATION_KEYS}
        for error in exc.errors()
    ]
    return error_response(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "validation_error",
        "Некорректные данные запроса",
        details,
    )


async def handle_http_exception(_: Request, exc: Exception) -> JSONResponse:
    """Обработать HTTP-исключения Starlette, например 404 на неизвестный путь."""
    if not isinstance(exc, StarletteHTTPException):  # pragma: no cover
        raise exc
    code, message = _HTTP_ERROR_CODES.get(exc.status_code, ("http_error", str(exc.detail)))
    headers: dict[str, Any] | None = getattr(exc, "headers", None)
    return error_response(exc.status_code, code, message, headers=headers)


async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    """Обработать любое непредвиденное исключение, не раскрывая подробностей."""
    logger.exception("Необработанная ошибка", exc_info=exc)
    return error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "internal_error",
        "Внутренняя ошибка сервера",
    )


_RESPONSE_DESCRIPTIONS: dict[int, str] = {
    status.HTTP_401_UNAUTHORIZED: "Требуется вход в систему",
    status.HTTP_404_NOT_FOUND: "Объект не найден",
    status.HTTP_409_CONFLICT: "Конфликт с текущим состоянием данных",
    status.HTTP_422_UNPROCESSABLE_CONTENT: "Некорректные данные запроса",
}


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """Описать ответы с ошибками для документации OpenAPI.

    Используется в параметре ``responses`` роутеров и эндпоинтов, чтобы
    в документации была схема единого формата, а не стандартная схема FastAPI.

    Args:
        status_codes: HTTP-коды ошибок, которые может вернуть эндпоинт.

    Returns:
        Словарь для параметра ``responses``.
    """
    return {
        code: {"model": ErrorResponse, "description": _RESPONSE_DESCRIPTIONS.get(code, "Ошибка")}
        for code in status_codes
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Подключить все обработчики исключений к приложению.

    Args:
        app: Приложение FastAPI.
    """
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_exception)
    app.add_exception_handler(Exception, handle_unexpected_error)
