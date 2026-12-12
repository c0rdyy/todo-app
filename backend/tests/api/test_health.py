from httpx import ASGITransport, AsyncClient

from todo_api.core.config import Environment, Settings
from todo_api.db.session import create_engine, create_session_factory
from todo_api.main import create_app


async def test_health_returns_ok_when_database_is_available(client: AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_health_returns_503_when_database_is_unavailable() -> None:
    settings = Settings(
        environment=Environment.TEST,
        database_url="postgresql+asyncpg://todo:todo@127.0.0.1:1/todo",
    )
    app = create_app(settings)
    engine = create_engine(settings)
    app.state.session_factory = create_session_factory(engine)

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/health")
    finally:
        await engine.dispose()

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unavailable"}


async def test_openapi_docs_are_served_under_api_prefix(client: AsyncClient) -> None:
    response = await client.get("/api/openapi.json")

    assert response.status_code == 200
    assert "/api/health" in response.json()["paths"]
