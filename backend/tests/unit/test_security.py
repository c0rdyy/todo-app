from datetime import UTC, datetime, timedelta

import jwt
import pytest

from todo_api.core.security import InvalidTokenError, PasswordHasher, TokenManager

SECRET = "x" * 32


@pytest.fixture(scope="module")
def hasher() -> PasswordHasher:
    return PasswordHasher()


@pytest.fixture
def tokens() -> TokenManager:
    return TokenManager(secret=SECRET, algorithm="HS256", ttl=timedelta(days=7))


def test_password_hash_is_argon2id_and_not_plain(hasher: PasswordHasher) -> None:
    password_hash = hasher.hash("correct horse")

    assert password_hash.startswith("$argon2id$")
    assert "correct horse" not in password_hash


def test_same_password_gets_different_hashes(hasher: PasswordHasher) -> None:
    assert hasher.hash("correct horse") != hasher.hash("correct horse")


def test_verify_accepts_right_password_and_rejects_wrong(hasher: PasswordHasher) -> None:
    password_hash = hasher.hash("correct horse")

    assert hasher.verify("correct horse", password_hash)
    assert not hasher.verify("wrong horse", password_hash)


def test_token_roundtrip(tokens: TokenManager) -> None:
    assert tokens.decode(tokens.create(42)) == 42


def test_expired_token_is_rejected(tokens: TokenManager) -> None:
    token = tokens.create(42, now=datetime.now(UTC) - timedelta(days=8))

    with pytest.raises(InvalidTokenError):
        tokens.decode(token)


def test_token_signed_with_other_secret_is_rejected(tokens: TokenManager) -> None:
    other = TokenManager(secret="y" * 32, algorithm="HS256", ttl=timedelta(days=7))

    with pytest.raises(InvalidTokenError):
        tokens.decode(other.create(42))


def test_token_with_none_algorithm_is_rejected(tokens: TokenManager) -> None:
    unsigned = jwt.encode(
        {"sub": "42", "iat": datetime.now(UTC), "exp": datetime.now(UTC) + timedelta(days=1)},
        key=None,
        algorithm="none",
    )

    with pytest.raises(InvalidTokenError):
        tokens.decode(unsigned)


@pytest.mark.parametrize(
    "payload",
    [
        {"iat": 0, "exp": 9_999_999_999},
        {"sub": "not-a-number", "iat": 0, "exp": 9_999_999_999},
    ],
)
def test_token_without_valid_subject_is_rejected(
    tokens: TokenManager, payload: dict[str, object]
) -> None:
    token = jwt.encode(payload, SECRET, algorithm="HS256")

    with pytest.raises(InvalidTokenError):
        tokens.decode(token)


def test_garbage_token_is_rejected(tokens: TokenManager) -> None:
    with pytest.raises(InvalidTokenError):
        tokens.decode("not-a-jwt")
