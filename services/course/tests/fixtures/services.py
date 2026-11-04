from unittest.mock import AsyncMock
import pytest_asyncio

from course.services.course_service import CourseService
from course.services.enrollment_service import EnrollmentService

from stubs.course_repository_stub import CourseRepositoryStub
from stubs.enrollment_repository_stub import EnrollmentRepositoryStub


@pytest_asyncio.fixture
async def course_service_with_repository_stub(db_mock, producer_mock) -> CourseService:
    repository = CourseRepositoryStub(db_mock)
    return CourseService(repository, producer_mock)


@pytest_asyncio.fixture
async def enrollment_service_with_repository_stub(db_mock) -> EnrollmentService:
    repository = EnrollmentRepositoryStub(db_mock)
    return EnrollmentService(repository)
