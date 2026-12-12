"""Хранилище задач в памяти для юнит-тестов сервиса."""

from collections.abc import Sequence
from datetime import UTC, datetime
from itertools import count

from todo_api.models import Task


class InMemoryTaskStore:
    """Поддельный репозиторий задач, совместимый с ``TaskStore``."""

    def __init__(self) -> None:
        self.tasks: dict[int, Task] = {}
        self._ids = count(1)

    async def list_for_user(self, user_id: int) -> Sequence[Task]:
        own = [t for t in self.tasks.values() if t.user_id == user_id]
        return sorted(own, key=lambda t: (t.position, t.id))

    async def get_for_user(self, task_id: int, user_id: int) -> Task | None:
        task = self.tasks.get(task_id)
        return task if task is not None and task.user_id == user_id else None

    async def next_position(self, user_id: int) -> int:
        positions = [t.position for t in self.tasks.values() if t.user_id == user_id]
        return max(positions, default=-1) + 1

    async def add(self, task: Task) -> Task:
        now = datetime.now(UTC)
        task.id = next(self._ids)
        task.created_at = now
        task.updated_at = now
        self.tasks[task.id] = task
        return task

    async def save(self, task: Task) -> Task:
        task.updated_at = datetime.now(UTC)
        return task

    async def delete(self, task: Task) -> None:
        del self.tasks[task.id]

    async def save_all(self, tasks: Sequence[Task]) -> None:
        for task in tasks:
            await self.save(task)

    async def delete_completed(self, user_id: int) -> int:
        done = [t.id for t in self.tasks.values() if t.user_id == user_id and t.is_completed]
        for task_id in done:
            del self.tasks[task_id]
        return len(done)


class FakeUnitOfWork:
    """Считает вызовы ``commit``, чтобы тесты видели фиксацию транзакции."""

    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1
