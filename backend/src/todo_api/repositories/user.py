"""Доступ к таблице пользователей."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models import User


class UserRepository:
    """Запросы к пользователям.

    Репозиторий не фиксирует транзакцию: это решает сервис.

    Args:
        session: Сессия базы данных текущего запроса.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        """Найти пользователя по идентификатору.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Пользователь или ``None``.
        """
        return await self._session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        """Найти пользователя по email.

        Args:
            email: Адрес почты в нижнем регистре.

        Returns:
            Пользователь или ``None``.
        """
        return await self._session.scalar(select(User).where(User.email == email))

    async def add(self, user: User) -> User:
        """Добавить пользователя и получить его идентификатор.

        Args:
            user: Новый пользователь.

        Returns:
            Тот же объект с заполненными ``id`` и ``created_at``.
        """
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return user
