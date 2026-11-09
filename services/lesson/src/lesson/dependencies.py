from contextlib import asynccontextmanager

from typing import Annotated

from fastapi import Depends, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import HTTPConnection

from lesson.clients import course_client
from lesson.clients.course_client import CourseClient
from lesson.database.db import async_session
from lesson.rabbitmq.event_repository import LessonEventRepository
from lesson.rabbitmq.event_service import LessonEventService
from lesson.rabbitmq.lesson_dsipatcher import LessonDispatcher
from lesson.rabbitmq.producer import LessonProducer
from lesson.repositories.course_repository import CourseRepository
from lesson.repositories.lesson_access_repository import LessonAccessRepository
from lesson.repositories.lesson_content_repository import \
    LessonContentRepository
from lesson.repositories.lesson_repository import LessonRepository
from lesson.repositories.lesson_test_case_repository import \
    LessonTestCaseRepository
from lesson.schemas.schemas import CurrentUser
from lesson.services.course_service import CourseService
from lesson.services.lesson_access_service import LessonAccessService
from lesson.services.lesson_content_service import LessonContentService
from lesson.services.lesson_service import LessonService
from lesson.services.lesson_test_case_service import LessonTestCaseService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def get_lesson_producer(conn: HTTPConnection) -> LessonProducer:
    lesson_exchange = conn.app.state.rabbit.lesson_exchange
    return LessonProducer(lesson_exchange)


async def get_course_client(conn: HTTPConnection) -> CourseClient:
    client = conn.app.state.http_client
    return CourseClient(client)


def get_lesson_access_service(
        db: AsyncSession = Depends(get_session),
        course_client: CourseClient = Depends(get_course_client),
) -> LessonAccessService:
    repository = LessonAccessRepository(db)
    return LessonAccessService(repository, course_client)


def get_lesson_service(
        db: AsyncSession = Depends(get_session),
        course_client: CourseClient = Depends(get_course_client),
        producer: LessonProducer = Depends(get_lesson_producer),
        access_service: LessonAccessService = Depends(get_lesson_access_service),
) -> LessonService:
    repository = LessonRepository(db)
    return LessonService(repository, course_client, producer, access_service)


def get_lesson_content_service(
        db: AsyncSession = Depends(get_session),
        course_client: CourseClient = Depends(get_course_client),
        access_service: LessonAccessService = Depends(get_lesson_access_service),
) -> LessonContentService:
    repository = LessonContentRepository(db)
    return LessonContentService(repository, course_client, access_service)


def get_lesson_test_case_service(
        db: AsyncSession = Depends(get_session),
        access_service: LessonAccessService = Depends(get_lesson_access_service),
) -> LessonTestCaseService:
    repository = LessonTestCaseRepository(db)
    return LessonTestCaseService(repository, access_service)


def get_course_service(
        db: AsyncSession = Depends(get_session),
) -> CourseService:
    repository = CourseRepository(db)
    return CourseService(repository)


async def get_current_user(
        x_user_id: Annotated[int, Header(alias='X-User-ID')],
        x_user_role: Annotated[str, Header(alias="X-User-Role")],
) -> CurrentUser:
    return CurrentUser(
        id=x_user_id,
        role=x_user_role,
    )


@asynccontextmanager
async def session_context():
    async with async_session() as session:
        yield session


def create_lesson_dispatcher(session: AsyncSession):
    repository = LessonEventRepository(session)
    service = LessonEventService(repository)
    return LessonDispatcher(service)
