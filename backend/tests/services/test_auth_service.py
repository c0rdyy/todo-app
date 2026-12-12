from datetime import timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.core.exceptions import AuthenticationError
from todo_api.core.security import InvalidTokenError, PasswordHasher, TokenManager
from todo_api.repositories.user import UserRepository
from todo_api.services.auth import (
    AuthService,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
)


@pytest.fixture(scope="module")
def hasher() -> PasswordHasher:
    return PasswordHasher()


@pytest.fixture
def service(db_session: AsyncSession, hasher: PasswordHasher) -> AuthService:
    tokens = TokenManager(secret="t" * 32, algorithm="HS256", ttl=timedelta(days=7))
    return AuthService(db_session, UserRepository(db_session), hasher, tokens)


async def test_register_stores_normalized_email_and_hash(service: AuthService) -> None:
    user = await service.register("  Artem@Example.COM ", "correct-horse")

    assert user.id is not None
    assert user.email == "artem@example.com"
    assert user.password_hash.startswith("$argon2id$")


async def test_register_rejects_taken_email_case_insensitively(service: AuthService) -> None:
    await service.register("artem@example.com", "correct-horse")

    with pytest.raises(EmailAlreadyRegisteredError):
        await service.register("ARTEM@example.com", "another-password")


async def test_authenticate_with_right_password(service: AuthService) -> None:
    registered = await service.register("artem@example.com", "correct-horse")

    user = await service.authenticate("Artem@example.com", "correct-horse")

    assert user.id == registered.id


@pytest.mark.parametrize(
    ("email", "password"),
    [("artem@example.com", "wrong-horse"), ("nobody@example.com", "correct-horse")],
)
async def test_authenticate_fails_the_same_way_for_wrong_password_and_unknown_email(
    service: AuthService, email: str, password: str
) -> None:
    await service.register("artem@example.com", "correct-horse")

    with pytest.raises(InvalidCredentialsError):
        await service.authenticate(email, password)


async def test_token_resolves_to_user(service: AuthService) -> None:
    user = await service.register("artem@example.com", "correct-horse")

    assert (await service.get_user_by_token(service.issue_token(user))).id == user.id


async def test_missing_token_is_rejected(service: AuthService) -> None:
    with pytest.raises(AuthenticationError):
        await service.get_user_by_token(None)


async def test_invalid_token_is_rejected(service: AuthService) -> None:
    with pytest.raises(InvalidTokenError):
        await service.get_user_by_token("garbage")


async def test_token_of_deleted_user_is_rejected(
    service: AuthService, db_session: AsyncSession
) -> None:
    user = await service.register("artem@example.com", "correct-horse")
    token = service.issue_token(user)
    await db_session.delete(user)
    await db_session.flush()

    with pytest.raises(AuthenticationError):
        await service.get_user_by_token(token)
