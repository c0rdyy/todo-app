"""Настройки приложения, читаемые из переменных окружения."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Окружение, в котором запущено приложение."""

    LOCAL = "local"
    TEST = "test"
    PRODUCTION = "production"


# Ключ для локального запуска и тестов. В продакшене запуск с ним запрещён.
DEV_JWT_SECRET = "dev-only-secret-change-me-in-production-0123456789"  # noqa: S105
JWT_SECRET_MIN_LENGTH = 32

_ASYNC_DRIVER_SCHEME = "postgresql+asyncpg://"
_PLAIN_SCHEMES = ("postgres://", "postgresql://")


class Settings(BaseSettings):
    """Конфигурация приложения.

    Значения берутся из переменных окружения или файла ``.env``.
    Имена переменных совпадают с именами полей без учёта регистра.

    Attributes:
        app_name: Название приложения в документации OpenAPI.
        environment: Текущее окружение.
        api_prefix: Общий префикс всех эндпоинтов API.
        database_url: Строка подключения к PostgreSQL.
        database_echo: Выводить ли SQL-запросы в лог.
        jwt_secret: Секрет для подписи токенов, не короче 32 символов.
        jwt_algorithm: Алгоритм подписи JWT.
        jwt_ttl_days: Срок жизни сессии в днях.
        cookie_secure: Ставить ли cookie флаг ``Secure`` (только HTTPS).
        static_dir: Каталог со сборкой фронтенда. Если задан, приложение
            отдаёт и страницы сайта. Локально фронтенд обычно запускают
            через Vite, и тогда параметр не нужен.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # Ошибка настроек печатается в лог при старте. Без этого флага в неё
        # попали бы значения переменных, например пароль из DATABASE_URL.
        hide_input_in_errors=True,
    )

    app_name: str = "Список задач"
    environment: Environment = Environment.LOCAL
    api_prefix: str = "/api"
    database_url: str = "postgresql+asyncpg://todo:todo@localhost:5432/todo"
    database_echo: bool = False
    jwt_secret: SecretStr = SecretStr(DEV_JWT_SECRET)
    jwt_algorithm: str = "HS256"
    jwt_ttl_days: int = 7
    cookie_secure: bool = False
    static_dir: Path | None = None

    @field_validator("database_url")
    @classmethod
    def use_async_driver(cls, value: str) -> str:
        """Привести строку подключения к асинхронному драйверу asyncpg.

        Хостинги вроде Render выдают адрес вида ``postgres://...``,
        а SQLAlchemy для асинхронной работы нужен ``postgresql+asyncpg://``.

        Args:
            value: Исходная строка подключения.

        Returns:
            Строка подключения со схемой ``postgresql+asyncpg://``.
        """
        for scheme in _PLAIN_SCHEMES:
            if value.startswith(scheme):
                return _ASYNC_DRIVER_SCHEME + value.removeprefix(scheme)
        return value

    @model_validator(mode="after")
    def check_jwt_secret(self) -> "Settings":
        """Не дать запустить продакшен со слабым или учебным секретом.

        Returns:
            Проверенные настройки.

        Raises:
            ValueError: Если секрет короче 32 символов или в продакшене
                используется ключ для разработки.
        """
        secret = self.jwt_secret.get_secret_value()
        if len(secret) < JWT_SECRET_MIN_LENGTH:
            msg = f"JWT_SECRET должен быть не короче {JWT_SECRET_MIN_LENGTH} символов"
            raise ValueError(msg)
        if self.environment is Environment.PRODUCTION and secret == DEV_JWT_SECRET:
            msg = "В продакшене нужно задать собственный JWT_SECRET"
            raise ValueError(msg)
        return self


@lru_cache
def get_settings() -> Settings:
    """Вернуть настройки приложения.

    Настройки читаются один раз и кешируются, поэтому функцию можно
    вызывать где угодно без повторного разбора окружения.

    Returns:
        Экземпляр настроек.
    """
    return Settings()
