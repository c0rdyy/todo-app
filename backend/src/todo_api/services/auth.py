"""Регистрация, вход и проверка сессии."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.core.exceptions import AuthenticationError, ConflictError
from todo_api.core.security import PasswordHasher, TokenManager
from todo_api.models import User
from todo_api.repositories.user import UserRepository


class EmailAlreadyRegisteredError(ConflictError):
    """Пользователь с таким email уже существует."""

    code = "email_already_registered"
    default_message = "Такой email уже зарегистрирован"


class InvalidCredentialsError(AuthenticationError):
    """Неверная пара email и пароль.

    Сообщение одинаковое для неизвестного email и неверного пароля,
    чтобы по ответу нельзя было узнать, зарегистрирован ли адрес.
    """

    code = "invalid_credentials"
    default_message = "Неверный email или пароль"


def normalize_email(email: str) -> str:
    """Привести email к виду, в котором он хранится в базе.

    Args:
        email: Адрес из запроса.

    Returns:
        Адрес без пробелов по краям и в нижнем регистре.
    """
    return email.strip().lower()


class AuthService:
    """Бизнес-логика учётных записей.

    Args:
        session: Сессия базы данных, сервис управляет её транзакцией.
        users: Репозиторий пользователей.
        hasher: Хешер паролей.
        tokens: Менеджер JWT.
    """

    def __init__(
        self,
        session: AsyncSession,
        users: UserRepository,
        hasher: PasswordHasher,
        tokens: TokenManager,
    ) -> None:
        self._session = session
        self._users = users
        self._hasher = hasher
        self._tokens = tokens

    async def register(self, email: str, password: str) -> User:
        """Зарегистрировать пользователя.

        Args:
            email: Адрес почты.
            password: Пароль в открытом виде.

        Returns:
            Созданный пользователь.

        Raises:
            EmailAlreadyRegisteredError: Если адрес уже занят.
        """
        email = normalize_email(email)
        if await self._users.get_by_email(email) is not None:
            raise EmailAlreadyRegisteredError
        user = User(email=email, password_hash=self._hasher.hash(password))
        try:
            await self._users.add(user)
            await self._session.commit()
        except IntegrityError as exc:
            # Два одновременных запроса с одним email: второй упрётся в UNIQUE.
            await self._session.rollback()
            raise EmailAlreadyRegisteredError from exc
        return user

    async def authenticate(self, email: str, password: str) -> User:
        """Проверить email и пароль.

        Args:
            email: Адрес почты.
            password: Пароль в открытом виде.

        Returns:
            Пользователь, если данные верны.

        Raises:
            InvalidCredentialsError: Если адрес не найден или пароль неверный.
        """
        user = await self._users.get_by_email(normalize_email(email))
        if user is None:
            self._hasher.verify_dummy(password)
            raise InvalidCredentialsError
        if not self._hasher.verify(password, user.password_hash):
            raise InvalidCredentialsError
        return user

    def issue_token(self, user: User) -> str:
        """Выпустить токен сессии для пользователя.

        Args:
            user: Пользователь, вошедший в систему.

        Returns:
            Подписанный JWT.
        """
        return self._tokens.create(user.id)

    async def get_user_by_token(self, token: str | None) -> User:
        """Найти пользователя по токену сессии.

        Args:
            token: JWT из cookie или ``None``, если cookie нет.

        Returns:
            Пользователь, которому выдан токен.

        Raises:
            AuthenticationError: Если токена нет, он недействителен
                или пользователь уже удалён.
        """
        if not token:
            raise AuthenticationError
        user = await self._users.get_by_id(self._tokens.decode(token))
        if user is None:
            raise AuthenticationError
        return user
