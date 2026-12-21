import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from server.config.database import get_db
from server.db.base import Base
import server.db.models  # noqa: F401 — регистрирует все таблицы в Base.metadata
from server.main import app


@pytest_asyncio.fixture
async def client():
    """Свежая in-memory БД и тестовый HTTP-клиент для каждого теста."""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestingSession = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with TestingSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
    await engine.dispose()


async def register_and_login(client: AsyncClient, username: str) -> dict:
    """Регистрирует пользователя, логинится и возвращает JWT-заголовки и его id."""
    r = await client.post("/api/v1/register", json={
        "email": f"{username}@example.com",
        "username": username,
        "password": "TestPass123!",
    })
    assert r.status_code == 200, r.text

    r = await client.post("/api/v1/token",
                          data={"username": username, "password": "TestPass123!"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]

    from jose import jwt
    from server.config.settings import settings
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    return {"headers": {"Authorization": f"Bearer {token}"}, "user_id": int(payload["sub"])}