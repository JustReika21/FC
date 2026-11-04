import pytest
from unittest.mock import AsyncMock, Mock

from sqlalchemy.ext.asyncio.session import AsyncSession


@pytest.fixture
def producer_mock():
    return AsyncMock()


@pytest.fixture
def db_mock():
    db = Mock(spec=AsyncSession)

    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()

    return db
