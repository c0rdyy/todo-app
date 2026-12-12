"""Схемы запросов и ответов для задач."""

from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from todo_api.models.task import TITLE_MAX_LENGTH

# Текст задачи: пробелы по краям обрезаются до проверки длины,
# поэтому строка из одних пробелов не проходит ``min_length=1``.
TaskTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX_LENGTH),
    Field(examples=["Купить молоко"]),
]


class TaskCreate(BaseModel):
    """Данные новой задачи."""

    title: TaskTitle


class TaskUpdate(BaseModel):
    """Частичное изменение задачи.

    Передаются только изменяемые поля, но хотя бы одно обязательно.
    """

    title: TaskTitle | None = None
    is_completed: bool | None = None

    @model_validator(mode="after")
    def check_not_empty(self) -> Self:
        """Запретить запрос, который ничего не меняет.

        Returns:
            Проверенная модель.

        Raises:
            ValueError: Если не передано ни одно поле.
        """
        if self.title is None and self.is_completed is None:
            msg = "Нужно передать title или is_completed"
            raise ValueError(msg)
        return self


class TaskRead(BaseModel):
    """Задача в ответе API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    is_completed: bool
    position: int
    created_at: datetime
    updated_at: datetime


class TaskOrderUpdate(BaseModel):
    """Новый порядок задач."""

    task_ids: list[int] = Field(
        description="Идентификаторы всех задач пользователя в новом порядке",
        examples=[[3, 1, 2]],
    )


class DeletedCount(BaseModel):
    """Результат массового удаления."""

    deleted_count: int = Field(ge=0, examples=[2])
