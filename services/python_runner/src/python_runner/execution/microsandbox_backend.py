import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from microsandbox import (
    ExecEventType, ExecHandle, ExecSink, Image, Network, Rlimit, RootDisk,
    Sandbox, SandboxNotFoundError, SecurityProfile, Stdin,
)

from python_runner.exc.exceptions import OutputLimitExceeded, SandboxCleanupError
from python_runner.execution.guest_supervisor import (
    OUTPUT_LIMIT_EXIT_CODE, REQUEST_HEADER, RESULT_HEADER, WORKER_RESULT_HEADER,
)
from python_runner.schemas.schemas import ProcessResult
from python_runner.settings import settings


GUEST_POLICY = Path(__file__).with_name('guest_policy.py').read_text(encoding='utf-8')
SUPERVISOR_SOURCE = Path(__file__).with_name('guest_supervisor.py').read_text(encoding='utf-8')
WORKER_SOURCE = '\n'.join((
    'import struct',
    f'REQUEST_HEADER = struct.Struct({REQUEST_HEADER.format!r})',
    f'WORKER_RESULT_HEADER = struct.Struct({WORKER_RESULT_HEADER.format!r})',
    f'OUTPUT_LIMIT_EXIT_CODE = {OUTPUT_LIMIT_EXIT_CODE}',
    GUEST_POLICY,
    Path(__file__).with_name('guest_worker.py').read_text(encoding='utf-8'),
))


class MicrosandboxBackend:
    @asynccontextmanager
    async def open(self, source: bytes):
        name = f'python-judge-{uuid4().hex}'
        sandbox = None
        try:
            async with asyncio.timeout(settings.PYTHON_RUNNER_STARTUP_TIMEOUT_SECONDS):
                sandbox = await Sandbox.create(
                    name,
                    image=Image.oci(
                        settings.MICROSANDBOX_PYTHON_IMAGE,
                        root_disk=RootDisk.tmpfs(size_mib=32),
                    ),
                    memory=settings.PYTHON_RUNNER_MEMORY_MIB,
                    cpus=settings.PYTHON_RUNNER_VCPU_COUNT,
                    max_duration=settings.PYTHON_RUNNER_SANDBOX_MAX_DURATION_SECONDS,
                    nested_virt=False,
                    security=SecurityProfile.RESTRICTED,
                    network=Network.none(),
                    ephemeral=True,
                )
            yield MicrosandboxSession(sandbox, source)
        finally:
            # Boot can fail after the runtime has persisted the VM identity.
            try:
                async with asyncio.timeout(12):
                    if sandbox is None:
                        sandbox = await Sandbox.get(name)
                    await sandbox.destroy(force=True, timeout=10)
            except SandboxNotFoundError:
                pass
            except Exception as exc:
                raise SandboxCleanupError('Не удалось удалить виртуальную машину для проверки решения') from exc


class MicrosandboxSession:
    def __init__(self, sandbox: Sandbox, source: bytes):
        self.sandbox = sandbox
        self.source = source
        self._channel: tuple[ExecHandle, ExecSink] | None = None
        self._compile_exit_code: int | None = None
        self._result_buffer = bytearray()

    async def compile(self) -> str | None:
        await self._connect()
        if self._compile_exit_code == 0:
            return None
        if self._compile_exit_code == 2:
            return 'Не удалось скомпилировать код Python'
        if self._compile_exit_code == 3:
            return 'В решении используется запрещённый импорт или операция'
        raise RuntimeError('Не удалось завершить проверку решения на Python')

    async def run(self, stdin: bytes, *, call_solve: bool = False) -> ProcessResult:
        handle, sink = await self._connect()
        if self._compile_exit_code != 0:
            raise RuntimeError('Не удалось запустить нескомпилированное решение')
        await sink.write(REQUEST_HEADER.pack(call_solve, len(stdin)) + stdin)
        return await self._read_process_result(handle)

    async def _connect(self) -> tuple[ExecHandle, ExecSink]:
        if self._channel is None:
            channel = await self._start_supervisor()
            result = await self._read_process_result(channel[0])
            self._compile_exit_code = result.exit_code
            self._channel = channel
        return self._channel

    async def _read_process_result(self, handle: ExecHandle) -> ProcessResult:
        header = await self._read_result(handle, RESULT_HEADER.size)
        output_limit_exceeded, exit_code, memory_bytes, stdout_size = RESULT_HEADER.unpack(header)
        if output_limit_exceeded:
            raise OutputLimitExceeded
        if stdout_size > settings.PYTHON_RUNNER_MAX_OUTPUT_BYTES:
            raise RuntimeError('Супервизор Python передал некорректный размер вывода')
        stdout = await self._read_result(handle, stdout_size)
        return ProcessResult(exit_code=exit_code, stdout=stdout, memory_bytes=memory_bytes)

    async def _start_supervisor(self) -> tuple[ExecHandle, ExecSink]:
        handle = await self.sandbox.exec_stream(
            'python3',
            [
                '-I', '-B', '-S', '-X', 'utf8', '-c', SUPERVISOR_SOURCE,
                WORKER_SOURCE, str(len(self.source)), str(settings.PYTHON_RUNNER_MAX_OUTPUT_BYTES),
            ],
            stdin=Stdin.pipe(),
            cwd='/tmp',
            user='root',
            rlimits=[
                Rlimit.cpu(settings.PYTHON_RUNNER_CPU_LIMIT_SECONDS),
                Rlimit.nproc(1),
                Rlimit.nofile(64),
            ],
        )
        sink = handle.take_stdin()
        if sink is None:
            raise RuntimeError('Microsandbox не открыл канал ввода супервизора Python')
        if self.source:
            await sink.write(self.source)
        return handle, sink

    async def _read_result(self, handle: ExecHandle, size: int) -> bytes:
        while len(self._result_buffer) < size:
            event = await handle.recv()
            if event is None or event.event_type in (
                ExecEventType.EXITED, ExecEventType.FAILED, ExecEventType.STDIN_ERROR,
            ):
                raise RuntimeError('Супервизор Python завершился до получения результата')
            if event.event_type == ExecEventType.STDOUT:
                self._result_buffer.extend(event.data or b'')
        result = bytes(self._result_buffer[:size])
        del self._result_buffer[:size]
        return result
