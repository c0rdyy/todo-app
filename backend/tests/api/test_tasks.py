"""API-тесты основных операций с задачами."""

from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

TASKS_URL = "/api/v1/tasks"
PASSWORD = "correct-horse-battery"


async def login_as(client: AsyncClient, email: str) -> AsyncClient:
    response = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": PASSWORD}
    )
    assert response.status_code == 201
    return client


@pytest.fixture
async def owner(client: AsyncClient) -> AsyncClient:
    return await login_as(client, "owner@example.com")


@pytest.fixture
async def stranger(app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield await login_as(client, "stranger@example.com")


async def create(client: AsyncClient, title: str) -> dict[str, Any]:
    response = await client.post(TASKS_URL, json={"title": title})
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


def error_code(response: Any) -> Any:
    return response.json()["error"]["code"]


async def test_new_user_has_empty_list(owner: AsyncClient) -> None:
    response = await owner.get(TASKS_URL)

    assert response.status_code == 200
    assert response.json() == []


async def test_create_returns_task_and_appends_to_end(owner: AsyncClient) -> None:
    first = await create(owner, "Купить молоко")
    second = await create(owner, "  Позвонить маме  ")

    assert set(first) == {"id", "title", "is_completed", "position", "created_at", "updated_at"}
    assert first["is_completed"] is False
    assert second["title"] == "Позвонить маме"
    assert second["position"] > first["position"]

    listed = (await owner.get(TASKS_URL)).json()
    assert [t["id"] for t in listed] == [first["id"], second["id"]]


async def test_title_of_max_length_is_accepted(owner: AsyncClient) -> None:
    task = await create(owner, "я" * 500)

    assert len(task["title"]) == 500


@pytest.mark.parametrize(
    "payload",
    [{"title": ""}, {"title": "   "}, {"title": "x" * 501}, {}, {"title": None}],
    ids=["empty", "spaces", "too-long", "missing", "null"],
)
async def test_create_rejects_invalid_title(owner: AsyncClient, payload: dict[str, Any]) -> None:
    response = await owner.post(TASKS_URL, json=payload)

    assert response.status_code == 422
    assert error_code(response) == "validation_error"
    assert (await owner.get(TASKS_URL)).json() == []


async def test_toggle_completion_back_and_forth(owner: AsyncClient) -> None:
    task = await create(owner, "Купить молоко")
    url = f"{TASKS_URL}/{task['id']}"

    done = await owner.patch(url, json={"is_completed": True})
    assert done.status_code == 200
    assert done.json()["is_completed"] is True
    assert done.json()["title"] == "Купить молоко"

    undone = await owner.patch(url, json={"is_completed": False})
    assert undone.json()["is_completed"] is False


async def test_edit_title(owner: AsyncClient) -> None:
    task = await create(owner, "Купить молоко")

    response = await owner.patch(f"{TASKS_URL}/{task['id']}", json={"title": " Купить кефир "})

    assert response.status_code == 200
    assert response.json()["title"] == "Купить кефир"


@pytest.mark.parametrize(
    "payload",
    [{}, {"title": "   "}, {"title": "x" * 501}, {"is_completed": "maybe"}],
    ids=["empty-body", "blank-title", "too-long", "bad-flag"],
)
async def test_update_rejects_invalid_payload(owner: AsyncClient, payload: dict[str, Any]) -> None:
    task = await create(owner, "Купить молоко")

    response = await owner.patch(f"{TASKS_URL}/{task['id']}", json=payload)

    assert response.status_code == 422
    assert (await owner.get(TASKS_URL)).json()[0]["title"] == "Купить молоко"


async def test_delete_removes_task(owner: AsyncClient) -> None:
    keep = await create(owner, "Оставить")
    drop = await create(owner, "Удалить")

    response = await owner.delete(f"{TASKS_URL}/{drop['id']}")

    assert response.status_code == 204
    assert [t["id"] for t in (await owner.get(TASKS_URL)).json()] == [keep["id"]]
    again = await owner.delete(f"{TASKS_URL}/{drop['id']}")
    assert again.status_code == 404


async def test_changes_persist_between_requests(owner: AsyncClient) -> None:
    task = await create(owner, "Купить молоко")
    await owner.patch(f"{TASKS_URL}/{task['id']}", json={"is_completed": True})

    listed = (await owner.get(TASKS_URL)).json()

    assert listed[0]["is_completed"] is True


async def test_users_see_only_their_own_tasks(owner: AsyncClient, stranger: AsyncClient) -> None:
    await create(owner, "Моя задача")
    await create(stranger, "Чужая задача")

    assert [t["title"] for t in (await owner.get(TASKS_URL)).json()] == ["Моя задача"]
    assert [t["title"] for t in (await stranger.get(TASKS_URL)).json()] == ["Чужая задача"]


async def test_foreign_task_cannot_be_changed_or_deleted(
    owner: AsyncClient, stranger: AsyncClient
) -> None:
    task = await create(owner, "Моя задача")
    url = f"{TASKS_URL}/{task['id']}"

    patch = await stranger.patch(url, json={"is_completed": True})
    delete = await stranger.delete(url)

    assert (patch.status_code, error_code(patch)) == (404, "task_not_found")
    assert (delete.status_code, error_code(delete)) == (404, "task_not_found")
    unchanged = (await owner.get(TASKS_URL)).json()
    assert unchanged[0]["is_completed"] is False


async def test_missing_task_gives_same_404_as_foreign(owner: AsyncClient) -> None:
    response = await owner.patch(f"{TASKS_URL}/999999", json={"is_completed": True})

    assert response.status_code == 404
    assert response.json()["error"] == {
        "code": "task_not_found",
        "message": "Задача не найдена",
        "details": None,
    }


@pytest.mark.parametrize(
    ("method", "path", "json"),
    [
        ("GET", "", None),
        ("POST", "", {"title": "Задача"}),
        ("PATCH", "/1", {"is_completed": True}),
        ("DELETE", "/1", None),
    ],
)
async def test_tasks_require_login(
    client: AsyncClient, method: str, path: str, json: dict[str, Any] | None
) -> None:
    response = await client.request(method, f"{TASKS_URL}{path}", json=json)

    assert response.status_code == 401
    assert error_code(response) == "not_authenticated"


async def complete(client: AsyncClient, task_id: int) -> None:
    response = await client.patch(f"{TASKS_URL}/{task_id}", json={"is_completed": True})
    assert response.status_code == 200


async def titles(client: AsyncClient) -> list[str]:
    return [t["title"] for t in (await client.get(TASKS_URL)).json()]


async def test_clear_completed_deletes_only_own_done_tasks(
    owner: AsyncClient, stranger: AsyncClient
) -> None:
    done = await create(owner, "Сделано")
    await create(owner, "В работе")
    foreign = await create(stranger, "Чужая сделанная")
    await complete(owner, done["id"])
    await complete(stranger, foreign["id"])

    response = await owner.delete(f"{TASKS_URL}/completed")

    assert response.status_code == 200
    assert response.json() == {"deleted_count": 1}
    assert await titles(owner) == ["В работе"]
    assert await titles(stranger) == ["Чужая сделанная"]


async def test_clear_completed_with_nothing_to_delete(owner: AsyncClient) -> None:
    await create(owner, "В работе")

    response = await owner.delete(f"{TASKS_URL}/completed")

    assert response.json() == {"deleted_count": 0}


async def test_reorder_saves_new_order(owner: AsyncClient) -> None:
    a, b, c = [await create(owner, title) for title in "ABC"]

    response = await owner.put(f"{TASKS_URL}/order", json={"task_ids": [c["id"], a["id"], b["id"]]})

    assert response.status_code == 200
    assert [(t["title"], t["position"]) for t in response.json()] == [
        ("C", 0),
        ("A", 1),
        ("B", 2),
    ]
    assert await titles(owner) == ["C", "A", "B"]


async def test_new_task_goes_after_reordered_ones(owner: AsyncClient) -> None:
    a, b = [await create(owner, title) for title in "AB"]
    await owner.put(f"{TASKS_URL}/order", json={"task_ids": [b["id"], a["id"]]})

    await create(owner, "C")

    assert await titles(owner) == ["B", "A", "C"]


@pytest.mark.parametrize(
    "case", ["missing", "duplicate", "unknown", "foreign"], ids=lambda case: case
)
async def test_reorder_rejects_mismatched_ids(
    owner: AsyncClient, stranger: AsyncClient, case: str
) -> None:
    a, b = [await create(owner, title) for title in "AB"]
    foreign = await create(stranger, "Чужая")
    task_ids = {
        "missing": [b["id"]],
        "duplicate": [b["id"], a["id"], a["id"]],
        "unknown": [b["id"], a["id"], 999999],
        "foreign": [b["id"], a["id"], foreign["id"]],
    }[case]

    response = await owner.put(f"{TASKS_URL}/order", json={"task_ids": task_ids})

    assert response.status_code == 422
    assert error_code(response) == "task_order_mismatch"
    assert await titles(owner) == ["A", "B"]
    assert await titles(stranger) == ["Чужая"]


async def test_reorder_rejects_malformed_body(owner: AsyncClient) -> None:
    response = await owner.put(f"{TASKS_URL}/order", json={"task_ids": ["x"]})

    assert response.status_code == 422
    assert error_code(response) == "validation_error"


@pytest.mark.parametrize(
    ("method", "path", "json"),
    [("DELETE", "/completed", None), ("PUT", "/order", {"task_ids": []})],
)
async def test_bulk_endpoints_require_login(
    client: AsyncClient, method: str, path: str, json: dict[str, Any] | None
) -> None:
    response = await client.request(method, f"{TASKS_URL}{path}", json=json)

    assert response.status_code == 401
