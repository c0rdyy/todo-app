"""Модель задачи."""

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, String, false
from sqlalchemy.orm import Mapped, mapped_column

from todo_api.db.base import Base, IdMixin, TimestampMixin

TITLE_MAX_LENGTH = 500


class Task(IdMixin, TimestampMixin, Base):
    """Задача из списка пользователя.

    Attributes:
        user_id: Владелец задачи. При удалении пользователя задачи удаляются.
        title: Текст задачи, от 1 до 500 символов, не из одних пробелов.
        is_completed: Отмечена ли задача выполненной.
        position: Порядковый номер в списке пользователя, начиная с 0.
    """

    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="title_not_blank"),
        Index(None, "user_id", "position"),
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
    )
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    is_completed: Mapped[bool] = mapped_column(server_default=false(), default=False)
    position: Mapped[int]

    def __repr__(self) -> str:
        return f"Task(id={self.id!r}, title={self.title!r}, is_completed={self.is_completed!r})"
