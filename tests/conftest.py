import os
import subprocess 
import sys 
from dataclasses import dataclass 
from pathlib import Path 

import httpx 
import pytest 
import pytest_asyncio 
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool 

from app.core.config import settings
from app.core.database import get_db 
from app.core.security import create_access_token
from app.main import app 

ROOT = Path(__file__).resolve().parent.parent 
TEST_DB_NAME = os.environ.get("TEST_DB_NAME", f"{settings.POSTGRES_DB}_test")

assert TEST_DB_NAME != settings.POSTGRES_DB, "Test DB must differ from the dev DB"

TEST_DB_URL = settings.database_url.set(database=TEST_DB_NAME)


@dataclass
class AuthUser:
    id: int
    email: str 
    headers: dict[str, str]


@pytest.fixture(scope="session", autouse=True)
def migrated_test_database():
    """Rebuild the test schema from the Alembic migrations once per run"""
    env = {**os.environ, "POSTGRES_DB": TEST_DB_NAME}
    for command in (["downgrade", "base"], ["upgrade", "head"]):
        subprocess.run(
            [sys.executable, "-m", "alembic", *command],
            cwd=ROOT,
            env=env,
            check=True 
        )


@pytest_asyncio.fixture 
async def db_connection():
    """One connection with an outer transaction, rolled back after the test."""
    engine = create_async_engine(TEST_DB_URL, poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        leaked = (
            await connection.execute(text("SELECT count(*) FROM users"))
        ).scalar_one()
        assert leaked == 0, "Test DB not clean: a previous test leaked committed data"
        yield connection 
        await transaction.rollback()
    await engine.dispose()


@pytest_asyncio.fixture 
async def client(db_connection): 
    async def override_get_db():
        async with AsyncSession(
            bind=db_connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False 
        ) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def make_user(client):
    counter = 0 

    async def _make(name: str = "User") -> AuthUser:
        nonlocal counter 
        counter += 1
        email = f"user{counter}@example.com"
        response = await client.post(
            "/auth/signup",
            json={"email": email, "name": name, "password": "password123"}
        )
        assert response.status_code == 201, response.text 
        user_id = response.json()["id"]
        token = create_access_token(user_id)
        return AuthUser(user_id, email, {"Authorization": f"Bearer {token}"})
    
    return _make 


@pytest_asyncio.fixture
async def alice(make_user):
    return await make_user("Alice")


@pytest_asyncio.fixture
async def bob(make_user):
    return await make_user("Bob")


@pytest_asyncio.fixture
async def carol(make_user):
    return await make_user("Carol")


@pytest_asyncio.fixture
async def dave(make_user):
    """Exists in the system but is never added to the test group."""
    return await make_user("Dave")


@pytest_asyncio.fixture
async def group(client, alice, bob, carol) -> int:
    """Alice creates 'Goa trip' and adds Bob and Carol. Returns the group id."""
    response = await client.post(
        "/groups", headers=alice.headers, json={"name": "Goa Trip"}
    )
    assert response.status_code == 201, response.text
    group_id = response.json()["id"]
    for member in (bob, carol):
        response = await client.post(
            f"/groups/{group_id}/members",
            headers=alice.headers,
            json={"email": member.email},
        )
        assert response.status_code == 201, response.text
    return group_id 