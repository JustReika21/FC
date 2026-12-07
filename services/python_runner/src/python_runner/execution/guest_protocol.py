from collections.abc import Awaitable, Callable
from pathlib import Path

from python_runner.exc.exceptions import OutputLimitExceeded
from python_runner.execution.guest_supervisor import (
    OUTPUT_LIMIT_EXIT_CODE, REQUEST_HEADER, RESULT_HEADER, WORKER_RESULT_HEADER,
)
from python_runner.schemas.schemas import ProcessResult
from python_runner.settings import settings


SUPERVISOR_SOURCE = Path(__file__).with_name('guest_supervisor.py').read_text(encoding='utf-8')
WORKER_SOURCE = '\n'.join((
    'import struct',
    f'REQUEST_HEADER = struct.Struct({REQUEST_HEADER.format!r})',
    f'WORKER_RESULT_HEADER = struct.Struct({WORKER_RESULT_HEADER.format!r})',
    f'OUTPUT_LIMIT_EXIT_CODE = {OUTPUT_LIMIT_EXIT_CODE}',
    Path(__file__).with_name('guest_policy.py').read_text(encoding='utf-8'),
    Path(__file__).with_name('guest_worker.py').read_text(encoding='utf-8'),
))


class GuestSession:
    def __init__(
        self,
        source: bytes,
        read: Callable[[int], Awaitable[bytes]],
        write: Callable[[bytes], Awaitable[None]],
    ) -> None:
        self._source = source
        self._read = read
        self._write = write
        self._compile_exit_code: int | None = None

    async def compile(self) -> str | None:
        if self._compile_exit_code is None:
            if self._source:
                await self._write(self._source)
            self._compile_exit_code = (await self._read_result()).exit_code

        if self._compile_exit_code == 0:
            return None
        if self._compile_exit_code == 2:
            return 'Не удалось скомпилировать код Python'
        if self._compile_exit_code == 3:
            return 'В решении используется запрещённый импорт или операция'
        raise RuntimeError('Не удалось завершить проверку решения на Python')

    async def run(self, stdin: bytes, *, call_solve: bool = False) -> ProcessResult:
        if await self.compile() is not None:
            raise RuntimeError('Не удалось запустить нескомпилированное решение')
        await self._write(REQUEST_HEADER.pack(call_solve, len(stdin)) + stdin)
        return await self._read_result()

    async def _read_result(self) -> ProcessResult:
        header = await self._read(RESULT_HEADER.size)
        output_limit_exceeded, exit_code, memory_bytes, stdout_size = RESULT_HEADER.unpack(header)
        if output_limit_exceeded:
            raise OutputLimitExceeded
        if stdout_size > settings.PYTHON_RUNNER_MAX_OUTPUT_BYTES:
            raise RuntimeError('Супервизор Python передал некорректный размер вывода')
        stdout = await self._read(stdout_size)
        return ProcessResult(exit_code=exit_code, stdout=stdout, memory_bytes=memory_bytes)
