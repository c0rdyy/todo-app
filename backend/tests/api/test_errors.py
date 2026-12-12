from collections.abc import AsyncIterator

import pytest
from fastapi import APIRouter, FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, Field

from todo_api.api.errors import error_responses
from todo_api.core.config import Settings
from todo_api.core.exceptions import (
    AuthenticationError,
    ConflictError,
    DomainValidationError,
    NotFoundError,
)
from todo_api.main import create_app


class TaskNotFoundError(NotFoundError):
    code = "task_not_found"
    default_message = "Задача не найдена"


class Credentials(BaseModel):
    email: str
    password: str = Field(min_length=8)


router = APIRouter(prefix="/test-errors")


@router.get("/not-found")
async def raise_not_found() -> None:
    raise TaskNotFoundError


@router.get("/conflict")
async def raise_conflict() -> None:
    raise ConflictError("Такой email уже зарегистрирован", details={"field": "email"})


@router.get("/unauthorized")
async def raise_unauthorized() -> None:
    raise AuthenticationError


@router.get("/domain-validation")
async def raise_domain_validation() -> None:
    raise DomainValidationError("Текст не может быть пустым")


@router.post("/validate", responses=error_responses(422))
async def validate(_: Credentials) -> None:
    return None


@router.get("/crash")
async def crash() -> None:
    raise RuntimeError("секретная подробность")


@pytest.fixture
def error_app(settings: Settings) -> FastAPI:
    app = create_app(settings)
    app.include_router(router)
    return app


@pytest.fixture
async def error_client(error_app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=error_app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.parametrize(
    ("path", "status_code", "code", "message"),
    [
        ("/test-errors/not-found", 404, "task_not_found", "Задача не найдена"),
        ("/test-errors/conflict", 409, "conflict", "Такой email уже зарегистрирован"),
        ("/test-errors/unauthorized", 401, "not_authenticated", "Требуется вход в систему"),
        ("/test-errors/domain-validation", 422, "validation_error", "Текст не может быть пустым"),
    ],
)
async def test_domain_errors_use_unified_format(
    error_client: AsyncClient, path: str, status_code: int, code: str, message: str
) -> None:
    response = await error_client.get(path)

    assert response.status_code == status_code
    assert response.json()["error"]["code"] == code
    assert response.json()["error"]["message"] == message


async def test_error_details_are_passed_through(error_client: AsyncClient) -> None:
    response = await error_client.get("/test-errors/conflict")

    assert response.json()["error"]["details"] == {"field": "email"}


async def test_request_validation_error_lists_fields_without_input(
    error_client: AsyncClient,
) -> None:
    response = await error_client.post(
        "/test-errors/validate", json={"email": "a@b.c", "password": "s3cr3t"}
    )

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["message"] == "Некорректные данные запроса"
    assert [item["loc"] for item in error["details"]] == [["body", "password"]]
    assert "s3cr3t" not in response.text


async def test_unknown_route_returns_404_in_unified_format(error_client: AsyncClient) -> None:
    response = await error_client.get("/api/no-such-route")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Ресурс не найден", "details": None}
    }


async def test_wrong_method_returns_405_in_unified_format(error_client: AsyncClient) -> None:
    response = await error_client.post("/api/health")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


async def test_unexpected_error_returns_500_without_details(error_client: AsyncClient) -> None:
    response = await error_client.get("/test-errors/crash")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "секретная" not in response.text


async def test_openapi_documents_unified_error_schema(error_client: AsyncClient) -> None:
    schema = (await error_client.get("/api/openapi.json")).json()

    response_422 = schema["paths"]["/test-errors/validate"]["post"]["responses"]["422"]
    assert response_422["content"]["application/json"]["schema"]["$ref"].endswith("/ErrorResponse")
