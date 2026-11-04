from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.rabbitmq.event_repository import LessonEventRepository
from lesson.rabbitmq.event_service import LessonEventService
from lesson.rabbitmq.lesson_dsipatcher import LessonDispatcher
from lesson.services.lesson_content_service import LessonContentService
from lesson.services.lesson_service import LessonService

from stubs.lesson_repository_stub import LessonRepositoryStub
from stubs.lesson_content_repository_stub import LessonContentRepositoryStub


@pytest_asyncio.fixture
async def lesson_service(
        db_mock,
        test_get_course_client_stub,
        producer_mock,
) -> LessonService:
    repository = LessonRepositoryStub(db_mock)
    return LessonService(repository, test_get_course_client_stub, producer_mock)


@pytest_asyncio.fixture
async def lesson_content_service(
        db_mock,
        test_get_course_client_stub,
) -> LessonContentService:
    repository = LessonContentRepositoryStub(db_mock)
    return LessonContentService(repository, test_get_course_client_stub)


@pytest_asyncio.fixture
async def dispatcher_with_mock(event_service):
    return LessonDispatcher(event_service)


@pytest_asyncio.fixture
async def lesson_event_service_with_mock(db_mock):
    repository = LessonEventRepository(db_mock)
    return LessonEventService(repository)


@pytest_asyncio.fixture
async def lesson_event_dispatcher(test_get_session):
    repository = LessonEventRepository(test_get_session)
    service = LessonEventService(repository)
    return LessonDispatcher(service)
