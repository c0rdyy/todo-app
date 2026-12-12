"""Раздача собранного фронтенда и SPA-fallback."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from todo_api.core.config import Settings
from todo_api.main import create_app
from todo_api.web import resolve_static_file

INDEX_HTML = "<!doctype html><title>Список задач</title>"


@pytest.fixture
def static_dir(tmp_path: Path) -> Path:
    (tmp_path / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "robots.txt").write_text("User-agent: *", encoding="utf-8")
    return tmp_path


@pytest.fixture
async def web_client(settings: Settings, static_dir: Path) -> AsyncIterator[AsyncClient]:
    app = create_app(settings.model_copy(update={"static_dir": static_dir}))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def test_root_serves_index(web_client: AsyncClient) -> None:
    response = await web_client.get("/")

    assert response.status_code == 200
    assert response.text == INDEX_HTML
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("path", ["/login", "/register", "/some/deep/route"])
async def test_frontend_routes_fall_back_to_index(web_client: AsyncClient, path: str) -> None:
    response = await web_client.get(path, params={"filter": "active"})

    assert response.status_code == 200
    assert response.text == INDEX_HTML


async def test_hashed_assets_are_cached_forever(web_client: AsyncClient) -> None:
    response = await web_client.get("/assets/index-abc123.js")

    assert response.status_code == 200
    assert response.text == "console.log(1)"
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"


async def test_other_files_are_revalidated(web_client: AsyncClient) -> None:
    response = await web_client.get("/robots.txt")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("path", ["/api", "/api/v1/nothing", "/api/unknown"])
async def test_unknown_api_paths_keep_json_404(web_client: AsyncClient, path: str) -> None:
    response = await web_client.get(path)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


async def test_api_still_works_next_to_frontend(web_client: AsyncClient) -> None:
    response = await web_client.get("/api/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/tasks" in response.json()["paths"]
    assert "/{path}" not in response.json()["paths"]


def test_resolve_static_file_blocks_path_traversal(static_dir: Path, tmp_path: Path) -> None:
    secret = tmp_path.parent / "secret.txt"
    secret.write_text("секрет", encoding="utf-8")

    assert resolve_static_file(static_dir, "../secret.txt") is None
    assert resolve_static_file(static_dir, "assets/../../secret.txt") is None
    assert resolve_static_file(static_dir, "assets") is None
    assert resolve_static_file(static_dir, "robots.txt") == (static_dir / "robots.txt").resolve()


async def test_traversal_request_gets_index_not_file(
    web_client: AsyncClient, static_dir: Path
) -> None:
    (static_dir.parent / "secret.txt").write_text("секрет", encoding="utf-8")

    response = await web_client.get("/%2e%2e/secret.txt")

    assert response.status_code == 200
    assert response.text == INDEX_HTML


def test_missing_index_fails_fast(settings: Settings, tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="npm run build"):
        create_app(settings.model_copy(update={"static_dir": tmp_path}))


async def test_without_static_dir_root_is_404(client: AsyncClient) -> None:
    response = await client.get("/")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
