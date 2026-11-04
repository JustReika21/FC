from contextlib import asynccontextmanager

from fastapi import FastAPI

from course.api.course_router import course_router
from course.api.enrollment_router import enrollment_router
from course.exc.exception_hanlders import register_course_exception_handlers
from course.rabbitmq.consumer import Consumer
from course.rabbitmq.rabbitmq_connect import RabbitMQ


@asynccontextmanager
async def lifespan(app: FastAPI):
    rabbit = RabbitMQ()
    app.state.rabbit = rabbit

    await rabbit.connect()
    lesson_consumer = Consumer(queue=rabbit.lesson_queue)

    await lesson_consumer.start()

    yield

    await lesson_consumer.stop()
    await rabbit.close()

app = FastAPI(lifespan=lifespan)

app.include_router(course_router, prefix='/api/v1/courses', tags=['courses'])
app.include_router(enrollment_router, prefix='/api/v1/enrollments', tags=['enrollments'])

register_course_exception_handlers(app)
