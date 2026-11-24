from contextlib import asynccontextmanager

from fastapi import FastAPI
from httpx import AsyncClient

from python_runner.dependencies import create_python_runner_dispatcher
from python_runner.execution.code_runner import PythonCodeRunner
from python_runner.rabbitmq.consumer import Consumer
from python_runner.rabbitmq.rabbitmq_connect import RabbitMQ
from python_runner.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not settings.PYTHON_RUNNER_EXECUTION_ENABLED:
        yield
        return

    app.state.http_client = AsyncClient(timeout=10)
    code_runner = PythonCodeRunner()
    await code_runner.check_runtime()

    rabbit = RabbitMQ()
    await rabbit.connect()
    consumer = Consumer(
        queue=rabbit.submission_queue,
        dispatcher=create_python_runner_dispatcher(
            app.state.http_client,
            rabbit.runner_exchange,
            code_runner,
        ),
    )
    await consumer.start()

    yield

    await consumer.stop()
    await rabbit.close()
    await app.state.http_client.aclose()


app = FastAPI(lifespan=lifespan)
