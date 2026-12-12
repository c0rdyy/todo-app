"""Зависимости FastAPI, общие для роутеров.

Здесь собирается граф объектов приложения: сессия → репозитории → сервисы.
Тесты подменяют любое звено через ``app.dependency_overrides``.
"""

from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from todo_api.core.config import Settings
from todo_api.core.security import AUTH_COOKIE_NAME, PasswordHasher, TokenManager
from todo_api.models import User
from todo_api.repositories.task import TaskRepository
from todo_api.repositories.user import UserRepository
from todo_api.services.auth import AuthService
from todo_api.services.task import TaskService

# Схема безопасности для OpenAPI. auto_error=False: отсутствие cookie
# обрабатывает сервис, чтобы ответ был в едином формате ошибок.
auth_cookie = APIKeyCookie(name=AUTH_COOKIE_NAME, auto_error=False)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Открыть сессию базы данных на время одного запроса.

    Фабрика сессий создаётся при старте приложения и хранится
    в ``app.state``. Сессия закрывается после ответа, а незафиксированные
    изменения откатываются.

    Args:
        request: Текущий HTTP-запрос.

    Yields:
        Асинхронная сессия SQLAlchemy.
    """
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_app_settings(request: Request) -> Settings:
    """Вернуть настройки, с которыми собрано приложение.

    Args:
        request: Текущий HTTP-запрос.

    Returns:
        Настройки приложения.
    """
    settings: Settings = request.app.state.settings
    return settings


SettingsDep = Annotated[Settings, Depends(get_app_settings)]


def get_password_hasher(request: Request) -> PasswordHasher:
    """Вернуть общий для приложения хешер паролей.

    Args:
        request: Текущий HTTP-запрос.

    Returns:
        Хешер паролей.
    """
    hasher: PasswordHasher = request.app.state.password_hasher
    return hasher


def get_token_manager(settings: SettingsDep) -> TokenManager:
    """Собрать менеджер JWT из настроек.

    Args:
        settings: Настройки приложения.

    Returns:
        Менеджер токенов.
    """
    return TokenManager(
        secret=settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
        ttl=timedelta(days=settings.jwt_ttl_days),
    )


def get_auth_service(
    session: SessionDep,
    hasher: Annotated[PasswordHasher, Depends(get_password_hasher)],
    tokens: Annotated[TokenManager, Depends(get_token_manager)],
) -> AuthService:
    """Собрать сервис авторизации для текущего запроса.

    Args:
        session: Сессия базы данных.
        hasher: Хешер паролей.
        tokens: Менеджер токенов.

    Returns:
        Сервис авторизации.
    """
    return AuthService(session, UserRepository(session), hasher, tokens)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


async def get_current_user(
    auth: AuthServiceDep,
    token: Annotated[str | None, Depends(auth_cookie)],
) -> User:
    """Определить пользователя по cookie сессии.

    Args:
        auth: Сервис авторизации.
        token: Значение cookie с JWT или ``None``.

    Returns:
        Текущий пользователь.

    Raises:
        AuthenticationError: Если пользователь не вошёл в систему.
    """
    return await auth.get_user_by_token(token)


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def get_task_service(session: SessionDep) -> TaskService:
    """Собрать сервис задач для текущего запроса.

    Args:
        session: Сессия базы данных.

    Returns:
        Сервис задач.
    """
    return TaskService(session, TaskRepository(session))


TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
