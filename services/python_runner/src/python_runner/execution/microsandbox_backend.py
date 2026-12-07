import asyncio
from contextlib import asynccontextmanager
from uuid import uuid4

from microsandbox import (
    ExecEventType, ExecHandle, ExecSink, Image, Network, Rlimit, RootDisk,
    Sandbox, SandboxNotFoundError, SecurityProfile, Stdin,
)

from python_runner.exc.exceptions import OutputLimitExceeded as OutputLimitExceeded
from python_runner.exc.exceptions import SandboxCleanupError
from python_runner.execution.guest_protocol import SUPERVISOR_SOURCE, WORKER_SOURCE, GuestSession
from python_runner.schemas.schemas import ProcessResult
from python_runner.settings import settings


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
        self._session: GuestSession | None = None
        self._result_buffer = bytearray()

    async def compile(self) -> str | None:
        session = await self._connect()
        return await session.compile()

    async def run(self, stdin: bytes, *, call_solve: bool = False) -> ProcessResult:
        session = await self._connect()
        return await session.run(stdin, call_solve=call_solve)

    async def _connect(self) -> GuestSession:
        if self._session is None:
            handle, sink = await self._start_supervisor()

            async def read(size: int) -> bytes:
                return await self._read_result(handle, size)

            self._session = GuestSession(self.source, read, sink.write)
        return self._session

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
