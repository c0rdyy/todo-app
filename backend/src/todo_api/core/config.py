"""Настройки приложения, читаемые из переменных окружения."""

from enum import StrEnum
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Окружение, в котором запущено приложение."""

    LOCAL = "local"
    TEST = "test"
    PRODUCTION = "production"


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
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Список задач"
    environment: Environment = Environment.LOCAL
    api_prefix: str = "/api"
    database_url: str = "postgresql+asyncpg://todo:todo@localhost:5432/todo"
    database_echo: bool = False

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


@lru_cache
def get_settings() -> Settings:
    """Вернуть настройки приложения.

    Настройки читаются один раз и кешируются, поэтому функцию можно
    вызывать где угодно без повторного разбора окружения.

    Returns:
        Экземпляр настроек.
    """
    return Settings()
