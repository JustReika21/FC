import asyncio
import json
import math
from contextlib import asynccontextmanager
from pathlib import PurePosixPath
from uuid import uuid4

from python_runner.exc.exceptions import SandboxCleanupError
from python_runner.execution.guest_protocol import SUPERVISOR_SOURCE, WORKER_SOURCE, GuestSession
from python_runner.execution.guest_supervisor import GVISOR_READY
from python_runner.settings import settings


SANDBOX_LABEL = 'ru.fc.python-runner=sandbox'
DOCKER_ENV = {'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': '/tmp'}


class GVisorBackend:
    def __init__(self) -> None:
        self._validated = False

    async def ready(self) -> bool:
        try:
            async with asyncio.timeout(0.75):
                reader, writer = await asyncio.open_unix_connection(settings.PYTHON_RUNNER_DOCKER_SOCKET)
                try:
                    writer.write(b'GET /_ping HTTP/1.1\r\nHost: docker\r\nConnection: close\r\n\r\n')
                    await writer.drain()
                    return (await reader.readline()).split()[1:2] == [b'200']
                finally:
                    writer.close()
                    await writer.wait_closed()
        except (OSError, TimeoutError, ValueError):
            return False

    @asynccontextmanager
    async def open(self, source: bytes):
        name = f'fc-python-judge-{uuid4().hex}'
        process: asyncio.subprocess.Process | None = None
        await self._validate_daemon()
        try:
            async with asyncio.timeout(settings.PYTHON_RUNNER_STARTUP_TIMEOUT_SECONDS):
                await self._docker(self._create_arguments(name, len(source)))
                process = await self._spawn(
                    ('container', 'start', '--attach', '--interactive', name),
                    stdin=asyncio.subprocess.PIPE,
                )
                reader, writer = process.stdout, process.stdin
                assert reader is not None and writer is not None

                async def read(size: int) -> bytes:
                    try:
                        return await reader.readexactly(size)
                    except asyncio.IncompleteReadError as exc:
                        raise RuntimeError('Супервизор gVisor завершился до получения результата') from exc

                async def write(data: bytes) -> None:
                    writer.write(data)
                    await writer.drain()

                if await read(len(GVISOR_READY)) != GVISOR_READY:
                    raise RuntimeError('Не удалось подтвердить запуск супервизора gVisor')

            yield GuestSession(source, read, write)
        finally:
            try:
                try:
                    if process is not None:
                        await self._stop_cli(process)
                finally:
                    await self._remove(name)
            except Exception as exc:
                raise SandboxCleanupError('Не удалось удалить песочницу gVisor') from exc

    async def _validate_daemon(self) -> None:
        if self._validated:
            return
        info = json.loads(await self._docker(('info', '--format', '{{json .}}')))
        if 'name=rootless' not in (info.get('SecurityOptions') or []):
            raise RuntimeError('Для gVisor нужен отдельный Docker в режиме rootless')
        if (
            str(info.get('CgroupVersion')) != '2'
            or info.get('CgroupDriver') != 'systemd'
            or not all(info.get(key) for key in ('MemoryLimit', 'SwapLimit', 'CpuCfsQuota', 'PidsLimit'))
        ):
            raise RuntimeError('Для gVisor нужны cgroup v2 и лимиты CPU, памяти и процессов')

        runtime = info.get('Runtimes', {}).get(settings.PYTHON_RUNNER_GVISOR_RUNTIME, {})
        if (
            PurePosixPath(runtime.get('path', '')).name != 'runsc'
            or '--platform=systrap' not in runtime.get('runtimeArgs', [])
        ):
            raise RuntimeError('В Docker не настроен рантайм runsc с Systrap')

        # A dedicated daemon belongs to one runner and may retain its old sandboxes after a crash.
        leftovers = await self._docker(('container', 'ls', '-aq', '--no-trunc', '--filter', f'label={SANDBOX_LABEL}'))
        for container in leftovers.decode().split():
            await self._remove(container)
        self._validated = True

    @staticmethod
    def _create_arguments(name: str, source_length: int) -> tuple[str, ...]:
        memory = f'{settings.PYTHON_RUNNER_MEMORY_MIB}m'
        cpu_limit = settings.PYTHON_RUNNER_CPU_LIMIT_SECONDS
        lifetime = math.ceil(settings.PYTHON_RUNNER_SANDBOX_MAX_DURATION_SECONDS)
        return (
            'container', 'create', '--interactive', '--name', name, '--label', SANDBOX_LABEL,
            '--runtime', settings.PYTHON_RUNNER_GVISOR_RUNTIME, '--pull', 'never',
            '--network', 'none', '--read-only', '--log-driver', 'none',
            '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777',
            '--cap-drop', 'ALL', '--cap-add', 'SETUID', '--cap-add', 'SETGID', '--cap-add', 'KILL',
            '--security-opt', 'no-new-privileges',
            '--memory', memory, '--memory-swap', memory,
            '--cpus', str(settings.PYTHON_RUNNER_GVISOR_CPUS), '--pids-limit', '64',
            '--ulimit', f'cpu={cpu_limit}:{cpu_limit}', '--ulimit', 'nproc=1:1', '--ulimit', 'nofile=64:64',
            '--user', '0:0', '--workdir', '/tmp', '--entrypoint', 'python3',
            settings.PYTHON_RUNNER_GVISOR_IMAGE,
            '-I', '-B', '-S', '-X', 'utf8', '-c', SUPERVISOR_SOURCE, WORKER_SOURCE,
            str(source_length), str(settings.PYTHON_RUNNER_MAX_OUTPUT_BYTES), str(lifetime),
        )

    async def _remove(self, name: str) -> None:
        try:
            await self._docker(('container', 'rm', '--force', '--volumes', '--', name))
        except RuntimeError:
            # A failed create may have left no container. Confirm absence before continuing.
            containers = await self._docker((
                'container', 'ls', '-a', '--no-trunc', '--filter', f'label={SANDBOX_LABEL}',
                '--format', '{{.ID}} {{.Names}}',
            ))
            if any(name in line.split() for line in containers.decode().splitlines()):
                raise

    async def _docker(self, arguments: tuple[str, ...]) -> bytes:
        process = await self._spawn(arguments)
        try:
            async with asyncio.timeout(8):
                stdout, _ = await process.communicate()
        except BaseException:
            await self._stop_cli(process)
            raise
        if process.returncode != 0:
            raise RuntimeError(f'Команда Docker завершилась ошибкой ({arguments[0]} {arguments[1]})')
        return stdout

    @staticmethod
    async def _stop_cli(process: asyncio.subprocess.Process) -> None:
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        async with asyncio.timeout(2):
            await process.communicate()

    @staticmethod
    async def _spawn(arguments: tuple[str, ...], *, stdin: int = asyncio.subprocess.DEVNULL):
        return await asyncio.create_subprocess_exec(
            'docker', '--host', f'unix://{settings.PYTHON_RUNNER_DOCKER_SOCKET}', *arguments,
            env=DOCKER_ENV, stdin=stdin, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
