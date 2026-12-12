"""Доменные исключения приложения.

Сервисы бросают эти исключения и ничего не знают про HTTP. Перевод
в HTTP-ответы с единым форматом делается в одном месте, в ``api/errors.py``.
"""

from typing import ClassVar


class AppError(Exception):
    """Базовое исключение приложения.

    Attributes:
        code: Стабильный машиночитаемый код ошибки для клиента.
        message: Понятное пользователю сообщение на русском.
        details: Дополнительные сведения, например список полей с ошибками.
    """

    code: ClassVar[str] = "app_error"
    default_message: ClassVar[str] = "Ошибка приложения"

    def __init__(self, message: str | None = None, *, details: object = None) -> None:
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class NotFoundError(AppError):
    """Запрошенный объект не найден или недоступен текущему пользователю."""

    code = "not_found"
    default_message = "Объект не найден"


class ConflictError(AppError):
    """Операция противоречит текущему состоянию данных."""

    code = "conflict"
    default_message = "Конфликт с текущим состоянием данных"


class AuthenticationError(AppError):
    """Пользователь не вошёл в систему или его сессия недействительна."""

    code = "not_authenticated"
    default_message = "Требуется вход в систему"


class DomainValidationError(AppError):
    """Данные корректны по форме, но нарушают бизнес-правило."""

    code = "validation_error"
    default_message = "Некорректные данные"
