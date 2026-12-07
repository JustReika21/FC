import asyncio
import logging
from contextlib import AsyncExitStack, asynccontextmanager, suppress

from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.exc import SQLAlchemyError

from submission.api.submission_router import submission_router
from submission.database.db import async_session
from submission.exc.exception_handlers import register_submission_exception_handlers
from submission.rabbitmq.consumer import Consumer
from submission.rabbitmq.rabbitmq_connect import RabbitMQ
from submission.repositories.submission_repository import SubmissionRepository
from submission.services.admission import SubmissionAdmission
from submission.settings import settings


logger = logging.getLogger(__name__)


async def expire_submissions() -> None:
    interval = min(5.0, settings.SUBMISSION_TIMEOUT_SECONDS / 4)
    while (cutoff := settings.submission_cutoff()) is not None:
        try:
            async with async_session() as session:
                await SubmissionRepository(session).expire_pending(cutoff)
                await session.commit()
        except SQLAlchemyError:
            logger.exception('Не удалось завершить просроченные отправки')
        await asyncio.sleep(interval)


async def stop_expiration(task: asyncio.Task[None]) -> None:
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncExitStack() as stack:
        app.state.http_client = await stack.enter_async_context(AsyncClient(timeout=10, trust_env=False))
        app.state.submission_admission = SubmissionAdmission(app.state.http_client, settings)
        rabbit = RabbitMQ()
        app.state.rabbit = rabbit
        stack.push_async_callback(rabbit.close)

        await rabbit.connect()
        for queue in (rabbit.lesson_queue, rabbit.code_runner_result_queue):
            consumer = Consumer(queue=queue)
            await consumer.start()
            stack.push_async_callback(consumer.stop)

        if settings.SUBMISSION_RUNNER_READY_URL is not None:
            expiration = asyncio.create_task(expire_submissions())
            stack.push_async_callback(stop_expiration, expiration)
        yield


app = FastAPI(lifespan=lifespan)
app.include_router(
    submission_router,
    prefix='/api/v1/courses/{course_id}/lessons/{lesson_id}/contents/{content_id}/submissions',
    tags=['submissions'],
)
register_submission_exception_handlers(app)
