"""Эндпоинты списка задач.

Все эндпоинты требуют входа и работают только с задачами текущего
пользователя. Чужая задача для API не существует и даёт 404.
"""

from fastapi import APIRouter, status

from todo_api.api.deps import CurrentUserDep, TaskServiceDep
from todo_api.api.errors import error_responses
from todo_api.schemas.task import (
    DeletedCount,
    TaskCreate,
    TaskOrderUpdate,
    TaskRead,
    TaskUpdate,
)

router = APIRouter(prefix="/tasks", tags=["Задачи"], responses=error_responses(401))


@router.get("", summary="Список задач")
async def list_tasks(user: CurrentUserDep, tasks: TaskServiceDep) -> list[TaskRead]:
    """Вернуть все задачи пользователя по порядку.

    Фильтры «активные» и «выполненные» применяет клиент: список одного
    пользователя небольшой, а счётчику всё равно нужны все задачи.

    Args:
        user: Текущий пользователь.
        tasks: Сервис задач.

    Returns:
        Задачи, отсортированные по позиции.
    """
    return [TaskRead.model_validate(task) for task in await tasks.list_tasks(user.id)]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Добавить задачу",
    responses=error_responses(422),
)
async def create_task(payload: TaskCreate, user: CurrentUserDep, tasks: TaskServiceDep) -> TaskRead:
    """Добавить задачу в конец списка.

    Args:
        payload: Текст задачи.
        user: Текущий пользователь.
        tasks: Сервис задач.

    Returns:
        Созданная задача.
    """
    task = await tasks.create_task(user.id, payload.title)
    return TaskRead.model_validate(task)


# Эндпоинты с постоянным путём объявлены раньше эндпоинтов с ``{task_id}``:
# иначе ``DELETE /tasks/completed`` попал бы в ``DELETE /tasks/{task_id}``
# и получил 422 за нечисловой идентификатор.


@router.delete("/completed", summary="Удалить выполненные")
async def clear_completed(user: CurrentUserDep, tasks: TaskServiceDep) -> DeletedCount:
    """Удалить все выполненные задачи пользователя.

    Args:
        user: Текущий пользователь.
        tasks: Сервис задач.

    Returns:
        Число удалённых задач.
    """
    return DeletedCount(deleted_count=await tasks.clear_completed(user.id))


@router.put("/order", summary="Изменить порядок", responses=error_responses(422))
async def reorder_tasks(
    payload: TaskOrderUpdate, user: CurrentUserDep, tasks: TaskServiceDep
) -> list[TaskRead]:
    """Сохранить новый порядок задач после перетаскивания.

    Args:
        payload: Идентификаторы всех задач в новом порядке.
        user: Текущий пользователь.
        tasks: Сервис задач.

    Returns:
        Задачи в новом порядке.
    """
    ordered = await tasks.reorder(user.id, payload.task_ids)
    return [TaskRead.model_validate(task) for task in ordered]


@router.patch("/{task_id}", summary="Изменить задачу", responses=error_responses(404, 422))
async def update_task(
    task_id: int, payload: TaskUpdate, user: CurrentUserDep, tasks: TaskServiceDep
) -> TaskRead:
    """Изменить текст задачи или отметку выполнения.

    Args:
        task_id: Идентификатор задачи.
        payload: Изменяемые поля.
        user: Текущий пользователь.
        tasks: Сервис задач.

    Returns:
        Изменённая задача.
    """
    task = await tasks.update_task(
        user.id, task_id, title=payload.title, is_completed=payload.is_completed
    )
    return TaskRead.model_validate(task)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить задачу",
    responses=error_responses(404, 422),
)
async def delete_task(task_id: int, user: CurrentUserDep, tasks: TaskServiceDep) -> None:
    """Удалить задачу.

    Args:
        task_id: Идентификатор задачи.
        user: Текущий пользователь.
        tasks: Сервис задач.
    """
    await tasks.delete_task(user.id, task_id)
