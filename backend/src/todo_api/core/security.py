"""Хеширование паролей и работа с JWT."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from todo_api.core.exceptions import AuthenticationError

# Имя cookie с токеном сессии. Константа, а не настройка: её же использует
# схема безопасности OpenAPI, которая создаётся при импорте.
AUTH_COOKIE_NAME = "access_token"


class PasswordHasher:
    """Хеширование и проверка паролей алгоритмом Argon2id."""

    def __init__(self) -> None:
        self._hash = PasswordHash((Argon2Hasher(),))
        # Хеш случайного пароля для выравнивания времени ответа, см. verify_dummy.
        self._dummy_hash = self._hash.hash("dummy-password-for-timing")

    def hash(self, password: str) -> str:
        """Захешировать пароль.

        Args:
            password: Пароль в открытом виде.

        Returns:
            Строка хеша со встроенной солью и параметрами алгоритма.
        """
        return self._hash.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        """Проверить, что пароль соответствует хешу.

        Args:
            password: Пароль в открытом виде.
            password_hash: Сохранённый хеш.

        Returns:
            ``True``, если пароль верный.
        """
        return self._hash.verify(password, password_hash)

    def verify_dummy(self, password: str) -> None:
        """Выполнить проверку пароля впустую.

        Вызывается, когда пользователь с таким email не найден, чтобы
        время ответа не выдавало, зарегистрирован ли адрес.

        Args:
            password: Пароль из запроса.
        """
        self._hash.verify(password, self._dummy_hash)


class InvalidTokenError(AuthenticationError):
    """Токен отсутствует, подделан или истёк."""

    code = "invalid_token"
    default_message = "Сессия недействительна, войдите снова"


@dataclass(frozen=True, slots=True)
class TokenManager:
    """Выпуск и проверка JWT доступа.

    Attributes:
        secret: Секрет подписи.
        algorithm: Алгоритм подписи, например ``HS256``.
        ttl: Срок жизни токена.
    """

    secret: str
    algorithm: str
    ttl: timedelta

    def create(self, user_id: int, *, now: datetime | None = None) -> str:
        """Выпустить токен для пользователя.

        Args:
            user_id: Идентификатор пользователя, записывается в ``sub``.
            now: Текущее время. Параметр нужен тестам.

        Returns:
            Подписанный JWT.
        """
        issued_at = now or datetime.now(UTC)
        payload = {
            "sub": str(user_id),
            "iat": issued_at,
            "exp": issued_at + self.ttl,
        }
        return jwt.encode(payload, self.secret, algorithm=self.algorithm)

    def decode(self, token: str) -> int:
        """Проверить токен и достать из него идентификатор пользователя.

        Args:
            token: JWT из cookie.

        Returns:
            Идентификатор пользователя.

        Raises:
            InvalidTokenError: Если подпись неверна, срок истёк или
                в токене нет корректного ``sub``.
        """
        try:
            payload = jwt.decode(
                token,
                self.secret,
                algorithms=[self.algorithm],
                options={"require": ["sub", "exp", "iat"]},
            )
            return int(payload["sub"])
        except (jwt.PyJWTError, ValueError) as exc:
            raise InvalidTokenError from exc
