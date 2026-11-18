from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, Header
from starlette.requests import HTTPConnection
from sqlalchemy.ext.asyncio import AsyncSession

from submission.clients.lesson_client import LessonClient
from submission.database.db import async_session
from submission.repositories.submission_repository import SubmissionRepository
from submission.schemas.schemas import CurrentUser
from submission.services.submission_service import SubmissionService
from submission.rabbitmq.event_repository import SubmissionEventRepository
from submission.rabbitmq.event_service import SubmissionEventService
from submission.rabbitmq.submission_dispatcher import SubmissionDispatcher
from submission.rabbitmq.producer import SubmissionProducer


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


@asynccontextmanager
async def session_context():
    async with async_session() as session:
        yield session


def create_submission_dispatcher(session: AsyncSession) -> SubmissionDispatcher:
    repository = SubmissionEventRepository(session)
    service = SubmissionEventService(repository)
    return SubmissionDispatcher(service)


def get_submission_producer(conn: HTTPConnection) -> SubmissionProducer:
    return SubmissionProducer(conn.app.state.rabbit.submission_exchange)


def get_lesson_client(conn: HTTPConnection) -> LessonClient:
    return LessonClient(conn.app.state.http_client)


def get_submission_service(
        db: AsyncSession = Depends(get_session),
        lesson_client: LessonClient = Depends(get_lesson_client),
        producer: SubmissionProducer = Depends(get_submission_producer),
) -> SubmissionService:
    repository = SubmissionRepository(db)
    return SubmissionService(repository, lesson_client, producer)


async def get_current_user(
        x_user_id: Annotated[int, Header(alias='X-User-ID')],
        x_user_role: Annotated[str, Header(alias='X-User-Role')],
) -> CurrentUser:
    return CurrentUser(
        id=x_user_id,
        role=x_user_role,
    )
