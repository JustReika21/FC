
import asyncio
import json
import os
import signal
import sys

from dataclasses import dataclass
from typing import Any

from python_runner.settings import settings


@dataclass(frozen=True)
class SubprocessLimits:
    per_test_timeout_seconds: float = 2.0
    total_timeout_seconds: float = 60.0
    max_request_bytes: int = 4 * 1024 * 1024
    max_output_bytes: int = 64 * 1024
    max_test_cases: int = 10_000
    terminate_timeout_seconds: float = 1.0


class OutputLimitExceeded(Exception):
    pass


class PythonCodeRunner:

    def __init__(self, limits: SubprocessLimits | None = None):
        self.limits = limits or SubprocessLimits(
            per_test_timeout_seconds=settings.PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS,
            total_timeout_seconds=settings.PYTHON_RUNNER_TOTAL_TIMEOUT_SECONDS,
            max_request_bytes=settings.PYTHON_RUNNER_MAX_REQUEST_BYTES,
            max_output_bytes=settings.PYTHON_RUNNER_MAX_OUTPUT_BYTES,
            max_test_cases=settings.PYTHON_RUNNER_MAX_TEST_CASES,
        )

    async def run(
        self,
        code: str,
        test_cases: list[dict[str, Any]],
    ) -> dict[str, Any]:

        if not isinstance(code, str):
            return self._failure("system_error", "Code must be a string")

        if not isinstance(test_cases, list):
            return self._failure("system_error", "Test cases must be a list")

        if not test_cases or len(test_cases) > self.limits.max_test_cases:
            return self._failure(
                "system_error",
                "Invalid test-case count",
            )

        request = {
            "code": code,
            "test_cases": test_cases,
            "per_test_timeout_seconds": self.limits.per_test_timeout_seconds,
            "max_output_bytes": self.limits.max_output_bytes,
            "allowed_imports": settings.PYTHON_RUNNER_ALLOWED_IMPORTS,
        }

        try:
            payload = json.dumps(
                request,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")

        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            return self._failure(
                "system_error",
                f"Invalid request: {exc}",
            )

        if len(payload) > self.limits.max_request_bytes:
            return self._failure(
                "system_error",
                "Submission and test cases exceed payload limit",
            )

        process = None

        try:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-I",
                "-c",
                _GUEST_RUNNER,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
                limit=self.limits.max_output_bytes + 1,
            )

            async with asyncio.timeout(
                self.limits.total_timeout_seconds
            ):
                stdout, stderr = await self._communicate_limited(
                    process,
                    payload,
                )

            return self._parse_result(
                stdout,
                stderr,
                process.returncode,
            )

        except TimeoutError:
            return self._failure(
                "time_limit_exceeded",
                "Execution exceeded overall timeout",
            )

        except OutputLimitExceeded:
            return self._failure(
                "system_error",
                "Subprocess output exceeded allowed limit",
            )

        except asyncio.CancelledError:
            raise

        except Exception as exc:
            return self._failure(
                "system_error",
                f"Subprocess execution failed: {exc}",
            )

        finally:
            if process is not None:
                await self._terminate_process(process)

    async def _communicate_limited(
        self,
        process: asyncio.subprocess.Process,
        payload: bytes,
    ) -> tuple[bytes, bytes]:

        async def read_limited(
            stream: asyncio.StreamReader,
        ) -> bytes:

            result = bytearray()

            while True:
                chunk = await stream.read(8192)

                if not chunk:
                    break

                result.extend(chunk)

                if len(result) > self.limits.max_output_bytes:
                    raise OutputLimitExceeded

            return bytes(result)

        async def write_stdin():
            if process.stdin is None:
                return

            try:
                process.stdin.write(payload)
                await process.stdin.drain()
            finally:
                process.stdin.close()
                await process.stdin.wait_closed()

        stdout_task = asyncio.create_task(
            read_limited(process.stdout)
        )

        stderr_task = asyncio.create_task(
            read_limited(process.stderr)
        )

        stdin_task = asyncio.create_task(write_stdin())
        wait_task = asyncio.create_task(process.wait())

        tasks = [
            stdout_task,
            stderr_task,
            stdin_task,
            wait_task,
        ]

        try:
            results = await asyncio.gather(*tasks)

            return results[0], results[1]

        except BaseException:
            for task in tasks:
                if not task.done():
                    task.cancel()

            await asyncio.gather(
                *tasks,
                return_exceptions=True,
            )

            raise

    async def _terminate_process(
        self,
        process: asyncio.subprocess.Process,
    ) -> None:

        try:
            if process.returncode is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

            await asyncio.wait_for(
                process.wait(),
                timeout=self.limits.terminate_timeout_seconds,
            )

        except (ProcessLookupError, TimeoutError):
            pass

    def _parse_result(
        self,
        stdout: bytes,
        stderr: bytes,
        exit_code: int | None,
    ) -> dict[str, Any]:

        if exit_code != 0:
            error = stderr.decode(
                "utf-8",
                errors="replace",
            )[:self.limits.max_output_bytes]

            return self._failure(
                "system_error",
                error or f"Runner exited with code {exit_code}",
            )

        try:
            result = json.loads(stdout)

        except (json.JSONDecodeError, UnicodeDecodeError):
            error = stderr.decode(
                "utf-8",
                errors="replace",
            )[:self.limits.max_output_bytes]

            return self._failure(
                "system_error",
                error or "Runner returned invalid JSON",
            )

        if not isinstance(result, dict):
            return self._failure(
                "system_error",
                "Runner returned a non-object result",
            )

        required = {
            "status",
            "total_passed",
            "execution_time_ms",
            "memory_bytes",
        }

        if not required.issubset(result):
            return self._failure(
                "system_error",
                "Runner result is missing required fields",
            )

        if not isinstance(result["status"], str):
            return self._failure(
                "system_error",
                "Invalid result status",
            )

        for field in (
            "total_passed",
            "execution_time_ms",
            "memory_bytes",
        ):
            value = result[field]

            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or value < 0
            ):
                return self._failure(
                    "system_error",
                    f"Invalid result field: {field}",
                )

        return result

    @staticmethod
    def _failure(
        status: str,
        error_message: str,
    ) -> dict[str, Any]:

        return {
            "status": status,
            "execution_time_ms": 0,
            "memory_bytes": 0,
            "total_passed": 0,
            "error_message": error_message,
            "failed_test_id": None,
        }



_GUEST_RUNNER = r'''
import contextlib
import io
import json
import sys
import time


class OutputLimitExceeded(Exception):
    pass


class LimitedStringIO(io.StringIO):
    def __init__(self, max_bytes):
        super().__init__()
        self.max_bytes = max_bytes
        self.written_bytes = 0

    def write(self, value):
        size = len(value.encode("utf-8", errors="replace"))

        if self.written_bytes + size > self.max_bytes:
            raise OutputLimitExceeded("Output limit exceeded")

        self.written_bytes += size
        return super().write(value)


def main():
    request = json.load(sys.stdin)

    code = request["code"]
    test_cases = request["test_cases"]
    timeout = request["per_test_timeout_seconds"]
    max_output = request["max_output_bytes"]

    results = {
        "status": "accepted",
        "total_passed": 0,
        "execution_time_ms": 0,
        "memory_bytes": 0,
        "error_message": None,
        "failed_test_id": None,
    }

    started = time.monotonic()

    try:
        compiled_code = compile(
            code,
            "<submission>",
            "exec",
        )

        for index, test in enumerate(test_cases):
            test_id = test.get("id", index)
            test_started = time.monotonic()

            input_data = test.get("input", "")
            expected = test.get("output", "")

            if not isinstance(input_data, str):
                input_data = str(input_data)

            if not isinstance(expected, str):
                expected = str(expected)

            # Отдельное окружение для каждого теста.
            namespace = {
                "__name__": "__main__",
            }

            fake_stdin = io.StringIO(input_data)

            captured_stdout = LimitedStringIO(max_output)
            captured_stderr = io.StringIO()

            old_stdin = sys.stdin

            try:
                sys.stdin = fake_stdin

                with contextlib.redirect_stdout(captured_stdout):
                    with contextlib.redirect_stderr(captured_stderr):
                        exec(
                            compiled_code,
                            namespace,
                            namespace,
                        )

                # Проверяем время выполнения.
                elapsed = time.monotonic() - test_started

                if elapsed > timeout:
                    results["status"] = "time_limit_exceeded"
                    results["failed_test_id"] = test_id
                    results["error_message"] = "Test timeout exceeded"
                    break

                actual = captured_stdout.getvalue()

                # Проверяем только stdout.
                # strip() игнорирует пробелы и переносы строк по краям.
                actual = actual.strip()
                expected = expected.strip()

                if actual != expected:
                    results["status"] = "wrong_answer"
                    results["failed_test_id"] = test_id
                    results["error_message"] = (
                        f"Expected: {expected!r}, got: {actual!r}"
                    )
                    break

                results["total_passed"] += 1

            except OutputLimitExceeded as exc:
                results["status"] = "output_limit_exceeded"
                results["failed_test_id"] = test_id
                results["error_message"] = str(exc)
                break

            except Exception as exc:
                results["status"] = "runtime_error"
                results["failed_test_id"] = test_id
                results["error_message"] = (
                    f"{type(exc).__name__}: {exc}"
                )[:max_output]
                break

            finally:
                sys.stdin = old_stdin

        if results["total_passed"] != len(test_cases):
            if results["status"] == "accepted":
                results["status"] = "wrong_answer"

    except SyntaxError as exc:
        results["status"] = "compilation_error"
        results["error_message"] = (
            f"{type(exc).__name__}: {exc}"
        )[:max_output]

    except Exception as exc:
        results["status"] = "system_error"
        results["error_message"] = (
            f"{type(exc).__name__}: {exc}"
        )[:max_output]

    results["execution_time_ms"] = int(
        (time.monotonic() - started) * 1000
    )

    sys.stdout.write(
        json.dumps(results, ensure_ascii=False)
    )


if __name__ == "__main__":
    main()
'''
