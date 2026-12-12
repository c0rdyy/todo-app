"""Модели базы данных.

Импорт всех моделей здесь нужен Alembic: он видит только таблицы,
зарегистрированные в ``Base.metadata``.
"""

from todo_api.models.task import Task
from todo_api.models.user import User

__all__ = ["Task", "User"]
