import asyncio
import json
import logging
import time
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from python_runner.exc.exceptions import OutputLimitExceeded, SandboxCleanupError
from python_runner.execution.function_input import parse_function_arguments
from python_runner.execution.gvisor_backend import GVisorBackend
from python_runner.execution.microsandbox_backend import MicrosandboxBackend
from python_runner.schemas.schemas import JudgeResult, ProcessResult, TestCase, WrongAnswerDetails
from python_runner.settings import settings


logger = logging.getLogger(__name__)


class SandboxSession(Protocol):
    async def compile(self) -> str | None: ...
    async def run(self, stdin: bytes, *, call_solve: bool = False) -> ProcessResult: ...


class SandboxBackend(Protocol):
    def open(self, source: bytes) -> AbstractAsyncContextManager[SandboxSession]: ...


class PythonCodeRunner:
    def __init__(self, backend: SandboxBackend | None = None):
        if backend is None:
            backend = GVisorBackend() if settings.PYTHON_RUNNER_BACKEND == 'gvisor' else MicrosandboxBackend()
        self.backend = backend
        self._available = True
        self._execution_lock = asyncio.Lock()

    async def ready(self) -> bool:
        if not self._available:
            return False
        if isinstance(self.backend, GVisorBackend):
            return await self.backend.ready()
        return True

    async def check_runtime(self) -> None:
        async with self.backend.open(b'print(input())') as sandbox:
            async with asyncio.timeout(settings.PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS):
                probe = await sandbox.run(b'runner-ready\n')
            if probe.exit_code != 0 or probe.stdout != b'runner-ready\n' or probe.memory_bytes <= 0:
                raise RuntimeError('Песочница не прошла проверку стандартного ввода и вывода')

    async def run(self, code: str, test_cases: list[dict]) -> JudgeResult:
        async with self._execution_lock:
            return await self._run(code, test_cases)

    async def _run(self, code: str, test_cases: list[dict]) -> JudgeResult:
        if not self._available:
            return JudgeResult(status='system_error', error_message='Сервис выполнения кода недоступен')
        try:
            source, tests = self._prepare(code, test_cases)
        except (ValueError, TypeError, KeyError, RecursionError):
            return JudgeResult(status='system_error', error_message='Некорректное решение или тестовые данные')

        try:
            async with self.backend.open(source) as sandbox:
                return await self._judge(sandbox, tests)
        except SandboxCleanupError:
            self._available = False
            logger.exception('Не удалось освободить ресурсы песочницы Python')
        return JudgeResult(status='system_error', error_message='Сервис выполнения кода недоступен')

    @staticmethod
    def _prepare(code: str, test_cases: list[dict]) -> tuple[bytes, list[TestCase]]:
        if not isinstance(code, str) or not isinstance(test_cases, list):
            raise ValueError
        source = code.encode()
        if len(source) > settings.PYTHON_RUNNER_MAX_SOURCE_BYTES:
            raise ValueError
        if not 0 < len(test_cases) <= settings.PYTHON_RUNNER_MAX_TEST_CASES:
            raise ValueError

        tests = []
        size = len(source)
        for case in test_cases:
            if not isinstance(case, dict):
                raise ValueError
            position = case['position']
            if type(position) is not int or position < 1:
                raise ValueError
            input_text = case['input']
            expected = case['output']
            if not isinstance(input_text, str) or not isinstance(expected, str):
                raise ValueError
            stdin = input_text.encode()
            size += len(stdin) + len(expected.encode())
            if size > settings.PYTHON_RUNNER_MAX_REQUEST_BYTES:
                raise ValueError

            expected_json = None
            arguments = parse_function_arguments(input_text)
            if arguments is not None:
                encoded_arguments = json.dumps(arguments, allow_nan=False, separators=(',', ':')).encode()
                size += max(0, len(encoded_arguments) - len(stdin))
                if size > settings.PYTHON_RUNNER_MAX_REQUEST_BYTES:
                    raise ValueError
                stdin = encoded_arguments
                expected_json = json.dumps(json.loads(expected), allow_nan=False, sort_keys=True)
            tests.append(TestCase(
                position=position, stdin=stdin, input_text=input_text, expected=expected, expected_json=expected_json,
            ))
        return source, tests

    @staticmethod
    async def _judge(sandbox: SandboxSession, tests: list[TestCase]) -> JudgeResult:
        started = time.monotonic()
        passed = 0
        status = 'accepted'
        error = None
        position = None
        memory_bytes = 0
        wrong_answer_details = None
        try:
            async with asyncio.timeout(settings.PYTHON_RUNNER_TOTAL_TIMEOUT_SECONDS):
                async with asyncio.timeout(settings.PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS):
                    error = await sandbox.compile()
                    if error is not None:
                        return JudgeResult(status='compilation_error', error_message=error)
                for case in tests:
                    position = case.position
                    async with asyncio.timeout(settings.PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS):
                        process = await sandbox.run(case.stdin, call_solve=case.expected_json is not None)
                    memory_bytes = max(memory_bytes, process.memory_bytes)
                    if process.exit_code:
                        status, error = 'runtime_error', 'Не удалось выполнить код Python'
                        break
                    try:
                        actual = process.stdout.decode()
                    except UnicodeDecodeError:
                        actual = None
                    expected = case.expected if case.expected_json is None else case.expected_json
                    if actual is None or actual.removesuffix('\n') != expected.removesuffix('\n'):
                        status, error = 'wrong_answer', 'Вывод не совпал с ожидаемым'
                        wrong_answer_details = WrongAnswerDetails(
                            input=case.input_text,
                            expected_output=case.expected,
                            actual_output=actual,
                        )
                        break
                    passed += 1
                    position = None
        except TimeoutError:
            status, error = 'time_limit_exceeded', 'Превышено время выполнения'
        except OutputLimitExceeded:
            status, error = 'runtime_error', 'Превышен лимит объёма вывода'

        return JudgeResult(
            status=status,
            total_passed=passed,
            execution_time_ms=int((time.monotonic() - started) * 1000),
            error_message=error,
            failed_test_position=position,
            wrong_answer_details=wrong_answer_details,
            memory_bytes=memory_bytes,
        )
