"""Настройки приложения, читаемые из переменных окружения."""

from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Окружение, в котором запущено приложение."""

    LOCAL = "local"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Конфигурация приложения.

    Значения берутся из переменных окружения или файла ``.env``.
    Имена переменных совпадают с именами полей без учёта регистра.

    Attributes:
        app_name: Название приложения в документации OpenAPI.
        environment: Текущее окружение.
        api_prefix: Общий префикс всех эндпоинтов API.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Список задач"
    environment: Environment = Environment.LOCAL
    api_prefix: str = "/api"


@lru_cache
def get_settings() -> Settings:
    """Вернуть настройки приложения.

    Настройки читаются один раз и кешируются, поэтому функцию можно
    вызывать где угодно без повторного разбора окружения.

    Returns:
        Экземпляр настроек.
    """
    return Settings()
