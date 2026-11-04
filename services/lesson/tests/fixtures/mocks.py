from typing import List
from unittest.mock import Mock, AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from stubs.course_client_stub import CourseClientStub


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


@pytest.fixture
def test_get_course_client_stub() -> CourseClientStub:
    return CourseClientStub()


@pytest.fixture
def event_service():
    service = AsyncMock()
    return service

