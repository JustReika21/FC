from python_runner.clients.lesson_client import LessonClient
from python_runner.rabbitmq.code_runner import PythonCodeRunner, SubprocessLimits
from python_runner.rabbitmq.code_runner_dispatcher import PythonRunnerDispatcher
from python_runner.rabbitmq.event_service import PythonRunnerEventService
from python_runner.rabbitmq.producer import PythonRunnerProducer
from python_runner.settings import settings


def create_python_runner_dispatcher(
    lesson_client: LessonClient,
    producer: PythonRunnerProducer,
) -> PythonRunnerDispatcher:
    limits = SubprocessLimits(
        per_test_timeout_seconds=settings.PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS,
        total_timeout_seconds=settings.PYTHON_RUNNER_TOTAL_TIMEOUT_SECONDS,
        max_request_bytes=settings.PYTHON_RUNNER_MAX_REQUEST_BYTES,
        max_output_bytes=settings.PYTHON_RUNNER_MAX_OUTPUT_BYTES,
        max_test_cases=settings.PYTHON_RUNNER_MAX_TEST_CASES,
    )
    code_runner = PythonCodeRunner(limits)
    service = PythonRunnerEventService(lesson_client, producer, code_runner)
    return PythonRunnerDispatcher(service)
