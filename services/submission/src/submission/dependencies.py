from contextlib import asynccontextmanager
from platform_identity import Identity, authenticated_user

from fastapi import Depends
from starlette.requests import HTTPConnection
from sqlalchemy.ext.asyncio import AsyncSession

from submission.clients.lesson_client import LessonClient
from submission.database.db import async_session
from submission.repositories.submission_repository import SubmissionRepository
from submission.schemas.schemas import CurrentUser
from submission.services.admission import SubmissionAdmission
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
    rabbit = conn.app.state.rabbit
    return SubmissionProducer(rabbit.submission_exchange, rabbit.submission_queue)


def get_lesson_client(conn: HTTPConnection) -> LessonClient:
    return LessonClient(conn.app.state.http_client)


def get_submission_admission(conn: HTTPConnection) -> SubmissionAdmission:
    return conn.app.state.submission_admission


def get_submission_service(
        db: AsyncSession = Depends(get_session),
        lesson_client: LessonClient = Depends(get_lesson_client),
        producer: SubmissionProducer = Depends(get_submission_producer),
        admission: SubmissionAdmission = Depends(get_submission_admission),
) -> SubmissionService:
    repository = SubmissionRepository(db)
    return SubmissionService(repository, lesson_client, producer, admission)


async def get_current_user(identity: Identity = Depends(authenticated_user)) -> CurrentUser:
    return CurrentUser(id=identity.id, role=identity.role)
