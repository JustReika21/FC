import pytest_asyncio

from lesson.schemas.schemas import CurrentUser


@pytest_asyncio.fixture
async def client(
    _client_factory,
    test_default_user: CurrentUser,
):
    async for c in _client_factory(test_default_user):
        yield c


@pytest_asyncio.fixture
async def admin_client(
    _client_factory,
    test_admin_user: CurrentUser,
):
    async for c in _client_factory(test_admin_user):
        yield c


@pytest_asyncio.fixture
async def second_client(
    _client_factory,
    test_second_user: CurrentUser,
):
    async for c in _client_factory(test_second_user):
        yield c