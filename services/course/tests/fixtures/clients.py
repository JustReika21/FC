from unittest.mock import AsyncMock

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from course.schemas.schemas import CurrentUser
from course.main import app
from course.dependencies import get_session, get_current_user, \
    get_course_producer


@pytest_asyncio.fixture
async def client(
        test_get_session: AsyncSession,
        test_default_user: CurrentUser,
        producer_mock: AsyncMock,
) -> AsyncClient:
    transport = ASGITransport(app=app)

    app.dependency_overrides[get_session] = lambda: test_get_session
    app.dependency_overrides[get_current_user] = lambda: test_default_user
    app.dependency_overrides[get_course_producer] = lambda: producer_mock


    async with AsyncClient(transport=transport, base_url='http://test') as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_client(
        test_get_session: AsyncSession,
        test_admin_user: CurrentUser,
        producer_mock: AsyncMock,
) -> AsyncClient:
    transport = ASGITransport(app=app)

    app.dependency_overrides[get_session] = lambda: test_get_session
    app.dependency_overrides[get_current_user] = lambda: test_admin_user
    app.dependency_overrides[get_course_producer] = lambda: producer_mock

    async with AsyncClient(transport=transport, base_url='http://test') as client:
        yield client

    app.dependency_overrides.clear()
