"""API-тесты регистрации, входа, выхода и текущего пользователя."""

from typing import Any

import pytest
from httpx import AsyncClient, Response

from todo_api.core.security import AUTH_COOKIE_NAME

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
LOGOUT_URL = "/api/v1/auth/logout"
ME_URL = "/api/v1/auth/me"

EMAIL = "artem@example.com"
PASSWORD = "correct-horse-battery"


async def register(client: AsyncClient, email: str = EMAIL, password: str = PASSWORD) -> Response:
    return await client.post(REGISTER_URL, json={"email": email, "password": password})


def error_code(response: Response) -> Any:
    return response.json()["error"]["code"]


def set_cookie_header(response: Response) -> str:
    headers = response.headers.get_list("set-cookie")
    matching = [h for h in headers if h.startswith(f"{AUTH_COOKIE_NAME}=")]
    assert len(matching) == 1
    return matching[0].lower()


async def test_register_returns_user_and_sets_httponly_cookie(client: AsyncClient) -> None:
    response = await register(client, email="  Artem@Example.COM ")

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == EMAIL
    assert set(body) == {"id", "email", "created_at"}
    cookie = set_cookie_header(response)
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "path=/" in cookie
    assert "max-age=604800" in cookie


async def test_register_logs_user_in(client: AsyncClient) -> None:
    await register(client)

    response = await client.get(ME_URL)

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


async def test_register_duplicate_email_returns_409(client: AsyncClient) -> None:
    await register(client)

    response = await register(client, email=EMAIL.upper())

    assert response.status_code == 409
    assert error_code(response) == "email_already_registered"


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": PASSWORD},
        {"email": EMAIL, "password": "short"},
        {"email": EMAIL, "password": "x" * 129},
        {"email": EMAIL},
    ],
    ids=["bad-email", "short-password", "long-password", "no-password"],
)
async def test_register_invalid_payload_returns_422(
    client: AsyncClient, payload: dict[str, str]
) -> None:
    response = await client.post(REGISTER_URL, json=payload)

    assert response.status_code == 422
    assert error_code(response) == "validation_error"
    assert AUTH_COOKIE_NAME not in response.cookies


async def test_login_with_valid_credentials_sets_cookie(client: AsyncClient) -> None:
    await register(client)
    client.cookies.clear()

    response = await client.post(LOGIN_URL, json={"email": EMAIL.upper(), "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL
    assert "httponly" in set_cookie_header(response)
    assert (await client.get(ME_URL)).status_code == 200


@pytest.mark.parametrize(
    ("email", "password"),
    [(EMAIL, "wrong-password"), ("nobody@example.com", PASSWORD)],
    ids=["wrong-password", "unknown-email"],
)
async def test_login_failure_is_indistinguishable(
    client: AsyncClient, email: str, password: str
) -> None:
    await register(client)
    client.cookies.clear()

    response = await client.post(LOGIN_URL, json={"email": email, "password": password})

    assert response.status_code == 401
    assert error_code(response) == "invalid_credentials"
    assert response.json()["error"]["message"] == "Неверный email или пароль"


async def test_me_without_cookie_returns_401(client: AsyncClient) -> None:
    response = await client.get(ME_URL)

    assert response.status_code == 401
    assert error_code(response) == "not_authenticated"


async def test_me_with_tampered_cookie_returns_401(client: AsyncClient) -> None:
    await register(client)
    token = client.cookies[AUTH_COOKIE_NAME]
    client.cookies.set(AUTH_COOKIE_NAME, token[:-2] + ("aa" if token[-2:] != "aa" else "bb"))

    response = await client.get(ME_URL)

    assert response.status_code == 401
    assert error_code(response) == "invalid_token"


async def test_logout_clears_cookie(client: AsyncClient) -> None:
    await register(client)

    response = await client.post(LOGOUT_URL)

    assert response.status_code == 204
    cookie = set_cookie_header(response)
    assert "max-age=0" in cookie
    assert AUTH_COOKIE_NAME not in client.cookies
    assert (await client.get(ME_URL)).status_code == 401


async def test_logout_without_session_is_allowed(client: AsyncClient) -> None:
    response = await client.post(LOGOUT_URL)

    assert response.status_code == 204


async def test_openapi_describes_cookie_security(client: AsyncClient) -> None:
    schema = (await client.get("/api/openapi.json")).json()

    schemes = schema["components"]["securitySchemes"]
    assert any(
        s == {"type": "apiKey", "in": "cookie", "name": AUTH_COOKIE_NAME} for s in schemes.values()
    )
    assert "/api/v1/auth/me" in schema["paths"]
