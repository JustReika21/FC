from contextlib import asynccontextmanager

from fastapi import FastAPI
from httpx import AsyncClient

from submission.api.submission_router import submission_router
from submission.exc.exception_handlers import register_submission_exception_handlers
from submission.rabbitmq.consumer import Consumer
from submission.rabbitmq.rabbitmq_connect import RabbitMQ


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = AsyncClient(timeout=10)
    rabbit = RabbitMQ()
    app.state.rabbit = rabbit

    await rabbit.connect()
    lesson_consumer = Consumer(queue=rabbit.lesson_queue)
    result_consumer = Consumer(queue=rabbit.code_runner_result_queue)

    await lesson_consumer.start()
    await result_consumer.start()

    yield

    await result_consumer.stop()
    await lesson_consumer.stop()
    await rabbit.close()

    await app.state.http_client.aclose()


app = FastAPI(lifespan=lifespan)
app.include_router(
    submission_router,
    prefix='/api/v1/courses/{course_id}/lessons/{lesson_id}/contents/{content_id}/submissions',
    tags=['submissions']
)
register_submission_exception_handlers(app)
