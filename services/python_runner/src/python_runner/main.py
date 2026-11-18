from contextlib import asynccontextmanager

from fastapi import FastAPI
from httpx import AsyncClient

from python_runner.dependencies import create_python_runner_dispatcher
from python_runner.rabbitmq.consumer import Consumer
from python_runner.rabbitmq.rabbitmq_connect import RabbitMQ
from python_runner.clients.lesson_client import LessonClient
from python_runner.rabbitmq.producer import PythonRunnerProducer


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = AsyncClient(timeout=10)
    rabbit = RabbitMQ()
    app.state.rabbit = rabbit

    await rabbit.connect()
    def dispatcher_factory():
        return create_python_runner_dispatcher(
            LessonClient(app.state.http_client),
            PythonRunnerProducer(rabbit.runner_exchange),
        )

    submission_consumer = Consumer(
        queue=rabbit.submission_queue,
        dispatcher_factory=dispatcher_factory,
    )

    await submission_consumer.start()

    yield

    await submission_consumer.stop()
    await rabbit.close()
    await app.state.http_client.aclose()


app = FastAPI(lifespan=lifespan)
