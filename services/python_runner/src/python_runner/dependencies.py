from aio_pika.abc import AbstractExchange
from httpx import AsyncClient

from python_runner.clients.lesson_client import LessonClient
from python_runner.execution.code_runner import PythonCodeRunner
from python_runner.rabbitmq.code_runner_dispatcher import PythonRunnerDispatcher
from python_runner.rabbitmq.event_service import PythonRunnerEventService
from python_runner.rabbitmq.producer import PythonRunnerProducer


def create_python_runner_dispatcher(
    http_client: AsyncClient,
    runner_exchange: AbstractExchange,
    code_runner: PythonCodeRunner,
) -> PythonRunnerDispatcher:
    service = PythonRunnerEventService(
        LessonClient(http_client),
        PythonRunnerProducer(runner_exchange),
        code_runner,
    )
    return PythonRunnerDispatcher(service)
