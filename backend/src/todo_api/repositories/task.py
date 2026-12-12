"""Доступ к таблице задач."""

from collections.abc import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models import Task


class TaskRepository:
    """Запросы к задачам.

    Каждый метод, который читает задачи, принимает ``user_id`` и ищет
    только среди задач этого пользователя. Так изоляция пользователей
    заложена в сам доступ к данным, а не в проверки выше.

    Репозиторий не фиксирует транзакцию: это решает сервис.

    Args:
        session: Сессия базы данных текущего запроса.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_user(self, user_id: int) -> Sequence[Task]:
        """Вернуть задачи пользователя по порядку.

        Args:
            user_id: Владелец задач.

        Returns:
            Задачи, отсортированные по ``position``, при равенстве по ``id``.
        """
        result = await self._session.scalars(
            select(Task).where(Task.user_id == user_id).order_by(Task.position, Task.id)
        )
        return result.all()

    async def get_for_user(self, task_id: int, user_id: int) -> Task | None:
        """Найти задачу пользователя по идентификатору.

        Args:
            task_id: Идентификатор задачи.
            user_id: Владелец задачи.

        Returns:
            Задача или ``None``, если её нет или она чужая.
        """
        return await self._session.scalar(
            select(Task).where(Task.id == task_id, Task.user_id == user_id)
        )

    async def next_position(self, user_id: int) -> int:
        """Вычислить позицию для новой задачи в конце списка.

        Args:
            user_id: Владелец задач.

        Returns:
            Максимальная позиция плюс один или 0 для пустого списка.
        """
        max_position = await self._session.scalar(
            select(func.max(Task.position)).where(Task.user_id == user_id)
        )
        return 0 if max_position is None else max_position + 1

    async def add(self, task: Task) -> Task:
        """Добавить задачу и получить значения, заполненные базой.

        Args:
            task: Новая задача.

        Returns:
            Тот же объект с ``id``, ``created_at`` и ``updated_at``.
        """
        self._session.add(task)
        return await self.save(task)

    async def save(self, task: Task) -> Task:
        """Записать изменения задачи и перечитать её из базы.

        Перечитывание нужно, потому что ``updated_at`` выставляет база.

        Args:
            task: Изменённая задача.

        Returns:
            Тот же объект с актуальными полями.
        """
        await self._session.flush()
        await self._session.refresh(task)
        return task

    async def delete(self, task: Task) -> None:
        """Удалить задачу.

        Args:
            task: Задача для удаления.
        """
        await self._session.delete(task)
        await self._session.flush()

    async def save_all(self, tasks: Sequence[Task]) -> None:
        """Записать изменения нескольких задач одной транзакцией.

        Args:
            tasks: Изменённые задачи.
        """
        await self._session.flush()
        for task in tasks:
            await self._session.refresh(task)

    async def delete_completed(self, user_id: int) -> int:
        """Удалить все выполненные задачи пользователя одним запросом.

        Args:
            user_id: Владелец задач.

        Returns:
            Число удалённых задач.
        """
        result = await self._session.scalars(
            delete(Task)
            .where(Task.user_id == user_id, Task.is_completed.is_(True))
            .returning(Task.id)
        )
        return len(result.all())
