from contextlib import asynccontextmanager

from fastapi import FastAPI

from lesson.api.course_router import course_router
from lesson.api.lesson_content_router import lesson_content_router
from lesson.api.lesson_router import lesson_router
from lesson.api.lesson_test_case import lesson_test_case_router, runner_test_case_router
from lesson.exc.exception_handlers import register_lesson_exception_handlers

from httpx import AsyncClient

from lesson.rabbitmq.consumer import Consumer
from lesson.rabbitmq.rabbitmq_connect import RabbitMQ


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = AsyncClient(timeout=10)
    rabbit = RabbitMQ()
    app.state.rabbit = rabbit

    await rabbit.connect()
    course_consumer = Consumer(queue=rabbit.course_queue)

    await course_consumer.start()

    yield

    await course_consumer.stop()
    await app.state.http_client.aclose()


app = FastAPI(lifespan=lifespan)

lessons_prefix = '/api/v1/courses/{course_id}/lessons'
contents_prefix = f'{lessons_prefix}/{{lesson_id}}/contents'

app.include_router(lesson_router, prefix=lessons_prefix, tags=['lessons'])
app.include_router(lesson_content_router, prefix=contents_prefix, tags=['contents'])
app.include_router(
    lesson_test_case_router,
    prefix=f'{contents_prefix}/{{lesson_content_id}}/test_cases',
    tags=['test_cases']
)
app.include_router(
    runner_test_case_router,
    prefix='/api/v1/lessons/{lesson_id}/contents/{lesson_content_id}/test_cases',
)
app.include_router(course_router, prefix='/api/v1/courses', tags=['courses'])

register_lesson_exception_handlers(app)
