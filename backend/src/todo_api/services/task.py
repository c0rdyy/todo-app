"""Бизнес-правила работы с задачами."""

from collections.abc import Sequence
from typing import Protocol

from todo_api.core.exceptions import DomainValidationError, NotFoundError
from todo_api.models import Task
from todo_api.models.task import TITLE_MAX_LENGTH


class TaskNotFoundError(NotFoundError):
    """Задачи нет или она принадлежит другому пользователю.

    Оба случая дают одну ошибку, чтобы по ответу нельзя было узнать,
    существует ли чужая задача с таким идентификатором.
    """

    code = "task_not_found"
    default_message = "Задача не найдена"


class InvalidTaskTitleError(DomainValidationError):
    """Текст задачи пустой или слишком длинный."""

    code = "invalid_task_title"
    default_message = f"Текст задачи должен быть от 1 до {TITLE_MAX_LENGTH} символов"


class TaskOrderMismatchError(DomainValidationError):
    """Новый порядок не совпадает с текущим набором задач.

    Бывает, если в списке есть чужие, несуществующие или повторяющиеся
    идентификаторы, или если какой-то задачи в нём не хватает. Чаще всего
    это значит, что список на клиенте устарел.
    """

    code = "task_order_mismatch"
    default_message = "Список задач изменился, обновите страницу"


class TaskStore(Protocol):
    """Хранилище задач, которое нужно сервису.

    Описано протоколом, чтобы сервис зависел от поведения, а не от
    SQLAlchemy. ``TaskRepository`` подходит под него, а в юнит-тестах
    используется хранилище в памяти.
    """

    async def list_for_user(self, user_id: int) -> Sequence[Task]:
        """Вернуть задачи пользователя по порядку."""
        ...

    async def get_for_user(self, task_id: int, user_id: int) -> Task | None:
        """Найти задачу пользователя или вернуть ``None``."""
        ...

    async def next_position(self, user_id: int) -> int:
        """Вернуть позицию для новой задачи в конце списка."""
        ...

    async def add(self, task: Task) -> Task:
        """Добавить задачу."""
        ...

    async def save(self, task: Task) -> Task:
        """Записать изменения задачи."""
        ...

    async def delete(self, task: Task) -> None:
        """Удалить задачу."""
        ...

    async def save_all(self, tasks: Sequence[Task]) -> None:
        """Записать изменения нескольких задач."""
        ...

    async def delete_completed(self, user_id: int) -> int:
        """Удалить выполненные задачи и вернуть их число."""
        ...


class UnitOfWork(Protocol):
    """То, чем сервис фиксирует изменения. ``AsyncSession`` подходит."""

    async def commit(self) -> None:
        """Зафиксировать транзакцию."""
        ...


def normalize_title(title: str) -> str:
    """Обрезать пробелы по краям и проверить длину текста задачи.

    Схема запроса делает ту же проверку, но правило принадлежит домену,
    поэтому сервис не полагается на то, что его вызывают только из API.

    Args:
        title: Текст из запроса.

    Returns:
        Текст без пробелов по краям.

    Raises:
        InvalidTaskTitleError: Если текст пустой, из одних пробелов
            или длиннее допустимого.
    """
    normalized = title.strip()
    if not normalized or len(normalized) > TITLE_MAX_LENGTH:
        raise InvalidTaskTitleError
    return normalized


class TaskService:
    """Операции со списком задач одного пользователя.

    Каждый метод принимает ``user_id`` владельца, а чужие задачи для
    сервиса не существуют.

    Args:
        uow: Объект для фиксации транзакции.
        tasks: Хранилище задач.
    """

    def __init__(self, uow: UnitOfWork, tasks: TaskStore) -> None:
        self._uow = uow
        self._tasks = tasks

    async def list_tasks(self, user_id: int) -> Sequence[Task]:
        """Вернуть все задачи пользователя по порядку.

        Args:
            user_id: Владелец задач.

        Returns:
            Задачи, отсортированные по позиции.
        """
        return await self._tasks.list_for_user(user_id)

    async def create_task(self, user_id: int, title: str) -> Task:
        """Добавить задачу в конец списка.

        Args:
            user_id: Владелец задачи.
            title: Текст задачи.

        Returns:
            Созданная задача.

        Raises:
            InvalidTaskTitleError: Если текст не проходит проверку.
        """
        task = Task(
            user_id=user_id,
            title=normalize_title(title),
            is_completed=False,
            position=await self._tasks.next_position(user_id),
        )
        await self._tasks.add(task)
        await self._uow.commit()
        return task

    async def update_task(
        self,
        user_id: int,
        task_id: int,
        *,
        title: str | None = None,
        is_completed: bool | None = None,
    ) -> Task:
        """Изменить текст или отметку выполнения.

        Поля со значением ``None`` не меняются.

        Args:
            user_id: Владелец задачи.
            task_id: Идентификатор задачи.
            title: Новый текст.
            is_completed: Новая отметка выполнения.

        Returns:
            Изменённая задача.

        Raises:
            TaskNotFoundError: Если задачи нет или она чужая.
            InvalidTaskTitleError: Если новый текст не проходит проверку.
        """
        task = await self._get_own(user_id, task_id)
        if title is not None:
            task.title = normalize_title(title)
        if is_completed is not None:
            task.is_completed = is_completed
        await self._tasks.save(task)
        await self._uow.commit()
        return task

    async def delete_task(self, user_id: int, task_id: int) -> None:
        """Удалить задачу.

        Позиции остальных задач не пересчитываются: порядок задаётся
        сравнением, и пропуски в номерах ему не мешают.

        Args:
            user_id: Владелец задачи.
            task_id: Идентификатор задачи.

        Raises:
            TaskNotFoundError: Если задачи нет или она чужая.
        """
        task = await self._get_own(user_id, task_id)
        await self._tasks.delete(task)
        await self._uow.commit()

    async def clear_completed(self, user_id: int) -> int:
        """Удалить все выполненные задачи пользователя.

        Args:
            user_id: Владелец задач.

        Returns:
            Число удалённых задач, 0 если удалять было нечего.
        """
        deleted = await self._tasks.delete_completed(user_id)
        await self._uow.commit()
        return deleted

    async def reorder(self, user_id: int, task_ids: Sequence[int]) -> Sequence[Task]:
        """Расставить задачи в заданном порядке.

        Клиент присылает идентификаторы всех своих задач в новом порядке,
        сервер проставляет позиции 0…n−1 в одной транзакции. Частичный
        список не принимается: так устаревший клиент не перепутает порядок
        задач, о которых он не знает.

        Args:
            user_id: Владелец задач.
            task_ids: Идентификаторы всех задач пользователя в новом порядке.

        Returns:
            Задачи в новом порядке.

        Raises:
            TaskOrderMismatchError: Если набор идентификаторов не совпадает
                с задачами пользователя или в нём есть повторы.
        """
        tasks = {task.id: task for task in await self._tasks.list_for_user(user_id)}
        if len(task_ids) != len(set(task_ids)) or set(task_ids) != tasks.keys():
            raise TaskOrderMismatchError
        ordered = [tasks[task_id] for task_id in task_ids]
        for position, task in enumerate(ordered):
            task.position = position
        await self._tasks.save_all(ordered)
        await self._uow.commit()
        return ordered

    async def _get_own(self, user_id: int, task_id: int) -> Task:
        task = await self._tasks.get_for_user(task_id, user_id)
        if task is None:
            raise TaskNotFoundError
        return task
