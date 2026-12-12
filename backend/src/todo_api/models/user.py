"""Модель пользователя."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from todo_api.db.base import Base, CreatedAtMixin, IdMixin

EMAIL_MAX_LENGTH = 320


class User(IdMixin, CreatedAtMixin, Base):
    """Зарегистрированный пользователь.

    Attributes:
        email: Адрес почты в нижнем регистре, уникален.
        password_hash: Хеш пароля Argon2id. Сам пароль не хранится.
    """

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(EMAIL_MAX_LENGTH), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, email={self.email!r})"
