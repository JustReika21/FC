import asyncio
import struct
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from microsandbox import (
    ExecEventType, Image, Network, Rlimit, RootDisk, Sandbox,
    SandboxNotFoundError, SecurityProfile,
)

from python_runner.exc.exceptions import SandboxCleanupError, \
    OutputLimitExceeded
from python_runner.schemas.schemas import ProcessResult
from python_runner.settings import settings


READ_SOURCE = (
    "import sys\n"
    "source = sys.stdin.buffer.read(int(sys.argv[1])).decode('utf-8')\n"
)
GUEST_POLICY = Path(__file__).with_name('guest_policy.py').read_text(encoding='utf-8')
CHECK_SUBMISSION = GUEST_POLICY + "\n" + READ_SOURCE + """
try:
    compiled = compile_submission(source)
except SyntaxError:
    raise SystemExit(2)
except SubmissionPolicyError:
    raise SystemExit(3)
"""
RESOURCE_REPORT = struct.Struct('!iQ')
SUPERVISE_PYTHON = """
import os
import struct
import subprocess
import sys

child = subprocess.Popen(
    [sys.executable, '-I', '-B', '-u', '-S', '-X', 'utf8', '-c', *sys.argv[1:]],
    user='nobody', group='nogroup', extra_groups=[],
)
_, status, usage = os.wait4(child.pid, 0)
child.returncode = os.waitstatus_to_exitcode(status)
# Linux wait4 reports ru_maxrss in KiB.
os.write(2, struct.pack('!iQ', child.returncode, usage.ru_maxrss * 1024))
"""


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

    async def compile(self) -> str | None:
        result = await self._execute(CHECK_SUBMISSION, b'')
        if result.exit_code == 0:
            return None
        if result.exit_code == 2:
            return 'Не удалось скомпилировать код Python'
        if result.exit_code == 3:
            return 'В решении используется запрещённый импорт или операция'
        raise RuntimeError('Не удалось завершить проверку решения на Python')

    async def run(self, stdin: bytes) -> ProcessResult:
        return await self._execute(
            CHECK_SUBMISSION + "\nexec(compiled, submission_namespace())",
            stdin,
        )

    async def _execute(self, script: str, stdin: bytes) -> ProcessResult:
        handle = await self.sandbox.exec_stream(
            'python3',
            ['-I', '-B', '-u', '-c', SUPERVISE_PYTHON, script, str(len(self.source))],
            stdin=self.source + stdin,
            cwd='/tmp',
            user='root',
            rlimits=[
                Rlimit.cpu(settings.PYTHON_RUNNER_CPU_LIMIT_SECONDS),
                Rlimit.nproc(1),
                Rlimit.nofile(64),
            ],
        )
        stdout = bytearray()
        stderr_tail = bytearray()
        output_bytes = 0
        limit = settings.PYTHON_RUNNER_MAX_OUTPUT_BYTES
        async for event in handle:
            if event.event_type in (ExecEventType.STDOUT, ExecEventType.STDERR):
                data = event.data or b''
                output_bytes += len(data)
                if event.event_type == ExecEventType.STDOUT:
                    stdout.extend(data)
                else:
                    stderr_tail = (stderr_tail + data)[-RESOURCE_REPORT.size:]
                if output_bytes - len(stderr_tail) > limit:
                    raise OutputLimitExceeded
            elif event.event_type == ExecEventType.EXITED and event.code is not None:
                # The privileged supervisor writes this trailer after reaping
                # the unprivileged child. Ignore any trailer on supervisor failure.
                if event.code != 0 or len(stderr_tail) != RESOURCE_REPORT.size:
                    raise RuntimeError('Супервизор Python не передал данные об использовании ресурсов процессом')
                exit_code, memory_bytes = RESOURCE_REPORT.unpack(stderr_tail)
                return ProcessResult(
                    exit_code=exit_code, stdout=bytes(stdout), memory_bytes=memory_bytes,
                )
            elif event.event_type == ExecEventType.FAILED:
                raise RuntimeError('Microsandbox не смог запустить Python')
        raise RuntimeError('Соединение с Microsandbox оборвалось до завершения процесса Python')
