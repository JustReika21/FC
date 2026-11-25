from contextlib import asynccontextmanager
from starlette.requests import HTTPConnection

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.db import async_session
from course.rabbitmq.course_dsipatcher import CourseDispatcher
from course.rabbitmq.course_event_repository import CourseEventRepository
from course.rabbitmq.course_event_service import CourseEventService
from course.rabbitmq.producer import CourseProducer
from course.repositories.course_repository import CourseRepository
from course.repositories.enrollment_repository import EnrollmentRepository
from course.schemas.schemas import CurrentUser
from course.services.course_service import CourseService
from platform_identity import Identity, authenticated_user

from course.services.enrollment_service import EnrollmentService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def get_course_producer(conn: HTTPConnection) -> CourseProducer:
    course_exchange = conn.app.state.rabbit.course_exchange
    return CourseProducer(course_exchange)


def get_course_service(
        db: AsyncSession = Depends(get_session),
        producer: CourseProducer = Depends(get_course_producer),
) -> CourseService:
    repository = CourseRepository(db)
    return CourseService(repository, producer)


def get_enrollment_service(
        db: AsyncSession = Depends(get_session)
) -> EnrollmentService:
    repository = EnrollmentRepository(db)
    return EnrollmentService(repository)


async def get_current_user(identity: Identity = Depends(authenticated_user)) -> CurrentUser:
    return CurrentUser(id=identity.id, role=identity.role)


@asynccontextmanager
async def session_context():
    async with async_session() as session:
        yield session


def create_course_dispatcher(session: AsyncSession):
    repository = CourseEventRepository(session)
    service = CourseEventService(repository)
    return CourseDispatcher(service)
