"""Схемы запросов и ответов авторизации."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

PASSWORD_MIN_LENGTH = 8
# Верхняя граница защищает от запросов с огромным паролем: Argon2 дорогой.
PASSWORD_MAX_LENGTH = 128


class RegisterRequest(BaseModel):
    """Данные для регистрации."""

    email: EmailStr = Field(examples=["artem@example.com"])
    password: str = Field(
        min_length=PASSWORD_MIN_LENGTH,
        max_length=PASSWORD_MAX_LENGTH,
        examples=["correct-horse-battery"],
    )


class LoginRequest(BaseModel):
    """Данные для входа.

    Правила длины пароля здесь мягче, чем при регистрации, чтобы ответ
    на неверный пароль не раскрывал требования к паролям.
    """

    email: EmailStr = Field(examples=["artem@example.com"])
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class UserRead(BaseModel):
    """Пользователь в ответах API. Хеш пароля сюда не входит."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    created_at: datetime
