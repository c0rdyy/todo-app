import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Connection, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.db.base import Base
from todo_api.models import Task, User


async def test_migrations_match_models(db_session: AsyncSession) -> None:
    def diff(connection: Connection) -> list[object]:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        return list(compare_metadata(context, Base.metadata))

    connection = await db_session.connection()

    assert await connection.run_sync(diff) == []


async def test_task_gets_defaults_from_database(db_session: AsyncSession) -> None:
    user = User(email="artem@example.com", password_hash="hash")
    db_session.add(user)
    await db_session.flush()
    task = Task(user_id=user.id, title="Купить молоко", position=0)
    db_session.add(task)
    await db_session.flush()
    await db_session.refresh(task)

    assert task.is_completed is False
    assert task.created_at is not None
    assert task.updated_at is not None


async def test_blank_title_is_rejected_by_database(db_session: AsyncSession) -> None:
    user = User(email="artem@example.com", password_hash="hash")
    db_session.add(user)
    await db_session.flush()
    db_session.add(Task(user_id=user.id, title="   ", position=0))

    with pytest.raises(IntegrityError, match="ck_tasks_title_not_blank"):
        await db_session.flush()


async def test_email_is_unique(db_session: AsyncSession) -> None:
    db_session.add(User(email="artem@example.com", password_hash="hash"))
    await db_session.flush()
    db_session.add(User(email="artem@example.com", password_hash="other"))

    with pytest.raises(IntegrityError, match="uq_users_email"):
        await db_session.flush()


async def test_deleting_user_deletes_their_tasks(db_session: AsyncSession) -> None:
    user = User(email="artem@example.com", password_hash="hash")
    db_session.add(user)
    await db_session.flush()
    db_session.add(Task(user_id=user.id, title="Задача", position=0))
    await db_session.flush()

    await db_session.delete(user)
    await db_session.flush()

    assert (await db_session.scalars(select(Task))).all() == []
