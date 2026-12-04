import pytest_asyncio

from lesson.rabbitmq.event_repository import LessonEventRepository
from lesson.rabbitmq.event_service import LessonEventService
from lesson.rabbitmq.lesson_dsipatcher import LessonDispatcher
from lesson.services.course_service import CourseService
from lesson.services.lesson_access_service import LessonAccessService
from lesson.services.lesson_content_service import LessonContentService
from lesson.services.lesson_service import LessonService

from stubs.lesson_repository_stub import LessonRepositoryStub
from stubs.lesson_content_repository_stub import LessonContentRepositoryStub
from stubs.course_repository_stub import CourseRepositoryStub


@pytest_asyncio.fixture
async def lesson_service(
        db_mock,
        test_get_course_client_stub,
        producer_mock,
) -> LessonService:
    repository = LessonRepositoryStub(db_mock)
    access_service = LessonAccessService(repository, test_get_course_client_stub)
    return LessonService(
        repository,
        producer_mock,
        access_service,
    )


@pytest_asyncio.fixture
async def lesson_content_service(
        db_mock,
        test_get_course_client_stub,
) -> LessonContentService:
    repository = LessonContentRepositoryStub(db_mock)
    access_service = LessonAccessService(LessonRepositoryStub(db_mock), test_get_course_client_stub)
    return LessonContentService(repository, test_get_course_client_stub, access_service)


@pytest_asyncio.fixture
async def course_service(
        db_mock,
        test_get_course_client_stub,
) -> CourseService:
    repository = CourseRepositoryStub(db_mock)
    return CourseService(repository)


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
