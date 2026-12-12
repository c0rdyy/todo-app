"""Юнит-тесты сервиса задач без базы данных."""

from collections.abc import Callable

import pytest

from tests.fakes.tasks import FakeUnitOfWork, InMemoryTaskStore
from todo_api.services.task import (
    InvalidTaskTitleError,
    TaskNotFoundError,
    TaskOrderMismatchError,
    TaskService,
    normalize_title,
)

OWNER = 1
STRANGER = 2


@pytest.fixture
def store() -> InMemoryTaskStore:
    return InMemoryTaskStore()


@pytest.fixture
def uow() -> FakeUnitOfWork:
    return FakeUnitOfWork()


@pytest.fixture
def service(uow: FakeUnitOfWork, store: InMemoryTaskStore) -> TaskService:
    return TaskService(uow, store)


async def test_create_appends_to_end_and_commits(service: TaskService, uow: FakeUnitOfWork) -> None:
    first = await service.create_task(OWNER, "Первая")
    second = await service.create_task(OWNER, "  Вторая  ")

    assert (first.position, second.position) == (0, 1)
    assert second.title == "Вторая"
    assert second.is_completed is False
    assert uow.commits == 2


async def test_positions_are_per_user(service: TaskService) -> None:
    await service.create_task(OWNER, "Моя")

    foreign = await service.create_task(STRANGER, "Чужая")

    assert foreign.position == 0


@pytest.mark.parametrize("title", ["", "   ", "\t\n", "x" * 501])
async def test_create_rejects_invalid_title(
    service: TaskService, uow: FakeUnitOfWork, title: str
) -> None:
    with pytest.raises(InvalidTaskTitleError):
        await service.create_task(OWNER, title)

    assert uow.commits == 0


def test_normalize_title_accepts_max_length() -> None:
    assert normalize_title(" " + "x" * 500 + " ") == "x" * 500


async def test_list_returns_only_own_tasks_in_order(service: TaskService) -> None:
    await service.create_task(OWNER, "Первая")
    await service.create_task(STRANGER, "Чужая")
    await service.create_task(OWNER, "Вторая")

    tasks = await service.list_tasks(OWNER)

    assert [t.title for t in tasks] == ["Первая", "Вторая"]


async def test_update_changes_only_given_fields(service: TaskService) -> None:
    task = await service.create_task(OWNER, "Купить молоко")

    updated = await service.update_task(OWNER, task.id, is_completed=True)
    assert (updated.title, updated.is_completed) == ("Купить молоко", True)

    updated = await service.update_task(OWNER, task.id, title=" Купить кефир ")
    assert (updated.title, updated.is_completed) == ("Купить кефир", True)


async def test_update_rejects_blank_title_and_keeps_old(service: TaskService) -> None:
    task = await service.create_task(OWNER, "Купить молоко")

    with pytest.raises(InvalidTaskTitleError):
        await service.update_task(OWNER, task.id, title="   ")

    assert task.title == "Купить молоко"


async def test_delete_removes_task(service: TaskService, store: InMemoryTaskStore) -> None:
    task = await service.create_task(OWNER, "Удалить")

    await service.delete_task(OWNER, task.id)

    assert store.tasks == {}


@pytest.mark.parametrize("operation", ["update", "delete"])
async def test_foreign_and_missing_tasks_are_not_found(
    service: TaskService, store: InMemoryTaskStore, operation: str
) -> None:
    task = await service.create_task(OWNER, "Моя")

    for user_id, task_id in [(STRANGER, task.id), (OWNER, task.id + 100)]:
        with pytest.raises(TaskNotFoundError):
            if operation == "update":
                await service.update_task(user_id, task_id, is_completed=True)
            else:
                await service.delete_task(user_id, task_id)

    assert store.tasks[task.id].is_completed is False


async def test_clear_completed_removes_only_own_done_tasks(
    service: TaskService, store: InMemoryTaskStore
) -> None:
    done = await service.create_task(OWNER, "Сделано")
    active = await service.create_task(OWNER, "В работе")
    foreign = await service.create_task(STRANGER, "Чужая сделанная")
    await service.update_task(OWNER, done.id, is_completed=True)
    await service.update_task(STRANGER, foreign.id, is_completed=True)

    assert await service.clear_completed(OWNER) == 1
    assert set(store.tasks) == {active.id, foreign.id}
    assert await service.clear_completed(OWNER) == 0


async def test_reorder_sets_positions_from_zero(service: TaskService) -> None:
    a = await service.create_task(OWNER, "A")
    b = await service.create_task(OWNER, "B")
    c = await service.create_task(OWNER, "C")

    ordered = await service.reorder(OWNER, [c.id, a.id, b.id])

    assert [(t.title, t.position) for t in ordered] == [("C", 0), ("A", 1), ("B", 2)]
    assert [t.title for t in await service.list_tasks(OWNER)] == ["C", "A", "B"]


async def test_reorder_of_empty_list_is_allowed(service: TaskService) -> None:
    assert await service.reorder(OWNER, []) == []


@pytest.mark.parametrize(
    "make_ids",
    [
        lambda a, b, f: [a],
        lambda a, b, f: [a, b, b],
        lambda a, b, f: [a, b, 999],
        lambda a, b, f: [a, b, f],
        lambda a, b, f: [b, a, a],
    ],
    ids=["missing", "duplicate", "unknown", "foreign", "duplicate-instead-of-missing"],
)
async def test_reorder_rejects_mismatched_ids(
    service: TaskService, uow: FakeUnitOfWork, make_ids: Callable[[int, int, int], list[int]]
) -> None:
    a = await service.create_task(OWNER, "A")
    b = await service.create_task(OWNER, "B")
    foreign = await service.create_task(STRANGER, "Чужая")
    commits_before = uow.commits

    with pytest.raises(TaskOrderMismatchError):
        await service.reorder(OWNER, make_ids(a.id, b.id, foreign.id))

    assert uow.commits == commits_before
    assert [t.position for t in await service.list_tasks(OWNER)] == [0, 1]
