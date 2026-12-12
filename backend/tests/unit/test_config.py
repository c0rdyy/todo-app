import pytest
from pydantic import SecretStr, ValidationError

from todo_api.core.config import Environment, Settings


def test_render_style_database_url_is_converted_to_asyncpg() -> None:
    settings = Settings(database_url="postgres://u:p@host:5432/db")

    assert settings.database_url == "postgresql+asyncpg://u:p@host:5432/db"


def test_short_jwt_secret_is_rejected() -> None:
    with pytest.raises(ValidationError, match="не короче 32"):
        Settings(jwt_secret=SecretStr("short"))


def test_production_refuses_dev_jwt_secret() -> None:
    with pytest.raises(ValidationError, match="собственный JWT_SECRET"):
        Settings(environment=Environment.PRODUCTION)


def test_production_accepts_own_secret() -> None:
    settings = Settings(environment=Environment.PRODUCTION, jwt_secret=SecretStr("z" * 40))

    assert settings.environment is Environment.PRODUCTION
