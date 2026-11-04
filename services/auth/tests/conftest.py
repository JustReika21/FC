from unittest.mock import Mock, AsyncMock

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession
from auth.main import app
from auth.services.service import UserService
from stubs.user_repository_stub import UserRepositoryStub


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url='http://test') as client:
        yield client


@pytest.fixture
def db_mock():
    db = Mock(spec=AsyncSession)

    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()

    return db


@pytest_asyncio.fixture
async def lesson_service_with_repository_stub(db_mock) -> UserService:
    repository = UserRepositoryStub(db_mock)
    return UserService(repository)
