from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from httpx import AsyncClient

from python_runner.dependencies import create_python_runner_dispatcher
from python_runner.execution.code_runner import PythonCodeRunner
from python_runner.rabbitmq.consumer import Consumer
from python_runner.rabbitmq.rabbitmq_connect import RabbitMQ
from python_runner.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.runner = None
    app.state.rabbit = None
    if not settings.PYTHON_RUNNER_EXECUTION_ENABLED:
        yield
        return

    code_runner = PythonCodeRunner()
    await code_runner.check_runtime()

    rabbit = RabbitMQ()
    async with AsyncClient(timeout=10) as http_client:
        try:
            await rabbit.connect()
            consumer = Consumer(
                queue=rabbit.submission_queue,
                dispatcher=create_python_runner_dispatcher(http_client, rabbit.runner_exchange, code_runner),
            )
            await consumer.start()
            app.state.rabbit = rabbit
            app.state.runner = code_runner
            try:
                yield
            finally:
                app.state.runner = None
                app.state.rabbit = None
                await consumer.stop()
        finally:
            await rabbit.close()


app = FastAPI(lifespan=lifespan)


@app.get('/readyz', include_in_schema=False)
async def ready() -> Response:
    rabbit = getattr(app.state, 'rabbit', None)
    runner = getattr(app.state, 'runner', None)
    if rabbit is None or not rabbit.ready or runner is None or not await runner.ready():
        return Response(status_code=503)
    return Response(status_code=200)
