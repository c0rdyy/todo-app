from datetime import UTC, datetime

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models import Task, User
from todo_api.repositories.task import TaskRepository


async def make_user(session: AsyncSession, email: str) -> User:
    user = User(email=email, password_hash="hash")
    session.add(user)
    await session.flush()
    return user


@pytest.fixture
def repo(db_session: AsyncSession) -> TaskRepository:
    return TaskRepository(db_session)


async def test_next_position_starts_at_zero_and_grows(
    db_session: AsyncSession, repo: TaskRepository
) -> None:
    user = await make_user(db_session, "a@example.com")
    assert await repo.next_position(user.id) == 0

    await repo.add(Task(user_id=user.id, title="Первая", position=0))
    await repo.add(Task(user_id=user.id, title="Вторая", position=5))

    assert await repo.next_position(user.id) == 6


async def test_add_fills_database_defaults(db_session: AsyncSession, repo: TaskRepository) -> None:
    user = await make_user(db_session, "a@example.com")

    task = await repo.add(Task(user_id=user.id, title="Купить молоко", position=0))

    assert task.id is not None
    assert task.is_completed is False
    assert task.created_at is not None
    assert task.updated_at is not None


async def test_list_is_ordered_and_isolated(db_session: AsyncSession, repo: TaskRepository) -> None:
    owner = await make_user(db_session, "owner@example.com")
    other = await make_user(db_session, "other@example.com")
    await repo.add(Task(user_id=owner.id, title="Вторая", position=1))
    await repo.add(Task(user_id=owner.id, title="Первая", position=0))
    await repo.add(Task(user_id=other.id, title="Чужая", position=0))

    tasks = await repo.list_for_user(owner.id)

    assert [t.title for t in tasks] == ["Первая", "Вторая"]


async def test_get_for_user_hides_foreign_task(
    db_session: AsyncSession, repo: TaskRepository
) -> None:
    owner = await make_user(db_session, "owner@example.com")
    other = await make_user(db_session, "other@example.com")
    task = await repo.add(Task(user_id=owner.id, title="Моя", position=0))

    assert await repo.get_for_user(task.id, owner.id) is task
    assert await repo.get_for_user(task.id, other.id) is None
    assert await repo.get_for_user(task.id + 1000, owner.id) is None


async def test_save_refreshes_updated_at(db_session: AsyncSession, repo: TaskRepository) -> None:
    user = await make_user(db_session, "a@example.com")
    task = await repo.add(Task(user_id=user.id, title="Старый текст", position=0))
    # Тест идёт внутри одной транзакции, а now() в ней не меняется.
    # Поэтому сначала сдвигаем updated_at в прошлое напрямую в базе.
    old = datetime(2000, 1, 1, tzinfo=UTC)
    await db_session.execute(update(Task).where(Task.id == task.id).values(updated_at=old))
    await db_session.refresh(task)
    assert task.updated_at == old

    task.title = "Новый текст"
    await repo.save(task)

    assert task.updated_at > old


async def test_delete_removes_task(db_session: AsyncSession, repo: TaskRepository) -> None:
    user = await make_user(db_session, "a@example.com")
    task = await repo.add(Task(user_id=user.id, title="Удалить", position=0))

    await repo.delete(task)

    assert await repo.list_for_user(user.id) == []


async def test_delete_completed_counts_only_own_done_tasks(
    db_session: AsyncSession, repo: TaskRepository
) -> None:
    owner = await make_user(db_session, "owner@example.com")
    other = await make_user(db_session, "other@example.com")
    await repo.add(Task(user_id=owner.id, title="Сделано 1", position=0, is_completed=True))
    await repo.add(Task(user_id=owner.id, title="Сделано 2", position=1, is_completed=True))
    await repo.add(Task(user_id=owner.id, title="В работе", position=2))
    await repo.add(Task(user_id=other.id, title="Чужая", position=0, is_completed=True))

    assert await repo.delete_completed(owner.id) == 2
    assert [t.title for t in await repo.list_for_user(owner.id)] == ["В работе"]
    assert len(await repo.list_for_user(other.id)) == 1


async def test_save_all_writes_new_positions(
    db_session: AsyncSession, repo: TaskRepository
) -> None:
    user = await make_user(db_session, "a@example.com")
    first = await repo.add(Task(user_id=user.id, title="Первая", position=0))
    second = await repo.add(Task(user_id=user.id, title="Вторая", position=1))

    first.position, second.position = 1, 0
    await repo.save_all([first, second])
    db_session.expunge_all()

    assert [t.title for t in await repo.list_for_user(user.id)] == ["Вторая", "Первая"]
