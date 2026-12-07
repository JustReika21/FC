import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from httpx import ASGITransport, AsyncClient

from python_runner import main
from python_runner.execution.gvisor_backend import SANDBOX_LABEL, GVisorBackend
from python_runner.execution.guest_supervisor import GVISOR_READY, REQUEST_HEADER, RESULT_HEADER
from python_runner.settings import settings


@pytest.mark.asyncio
async def test_does_not_use_a_rootful_docker_daemon(monkeypatch):
    backend = GVisorBackend()
    docker = AsyncMock(return_value=json.dumps({'SecurityOptions': ['name=seccomp']}).encode())
    monkeypatch.setattr(backend, '_docker', docker)

    with pytest.raises(RuntimeError, match='rootless'):
        async with backend.open(b'print(1)'):
            pytest.fail('Супервизор не должен стартовать')

    docker.assert_awaited_once_with(('info', '--format', '{{json .}}'))


@pytest.mark.asyncio
async def test_gvisor_session_uses_a_private_container_and_existing_protocol(monkeypatch):
    backend = GVisorBackend()
    daemon_info = {
        'SecurityOptions': ['name=rootless'], 'CgroupVersion': '2', 'CgroupDriver': 'systemd',
        'MemoryLimit': True, 'SwapLimit': True, 'CpuCfsQuota': True, 'PidsLimit': True,
        'Runtimes': {settings.PYTHON_RUNNER_GVISOR_RUNTIME: {
            'path': '/usr/bin/runsc', 'runtimeArgs': ['--platform=systrap', '--gvisor-marker-file=true'],
        }},
    }
    docker = AsyncMock(side_effect=[json.dumps(daemon_info).encode(), b'', b'id\n', b''])
    reader = asyncio.StreamReader()
    reader.feed_data(GVISOR_READY + RESULT_HEADER.pack(False, 0, 4096, 0))
    reader.feed_data(RESULT_HEADER.pack(False, 0, 8192, 3) + b'42\n')
    stdin = Mock(drain=AsyncMock())
    process = SimpleNamespace(stdout=reader, stdin=stdin, returncode=0, communicate=AsyncMock())
    monkeypatch.setattr(backend, '_docker', docker)
    monkeypatch.setattr(backend, '_spawn', AsyncMock(return_value=process))

    source = b'print(input())'
    async with backend.open(source) as sandbox:
        assert await sandbox.compile() is None
        result = await sandbox.run(b'42\n')

    assert result.stdout == b'42\n'
    assert result.memory_bytes == 8192
    assert [call.args[0] for call in stdin.write.call_args_list] == [
        source, REQUEST_HEADER.pack(False, 3) + b'42\n',
    ]
    create = docker.await_args_list[2].args[0]
    assert SANDBOX_LABEL in create
    assert create[create.index('--runtime') + 1] == settings.PYTHON_RUNNER_GVISOR_RUNTIME
    assert create[create.index('--network') + 1] == 'none'
    assert create[create.index('--pull') + 1] == 'never'
    assert '--read-only' in create
    assert '--volume' not in create
    assert source.decode() not in create
    assert docker.await_args.args[0][-1] == create[create.index('--name') + 1]
    process.communicate.assert_awaited_once()


@pytest.mark.asyncio
async def test_unconfirmed_guest_cannot_receive_source(monkeypatch):
    backend = GVisorBackend()
    reader = asyncio.StreamReader()
    reader.feed_data(b'FAKE')
    stdin = Mock(drain=AsyncMock())
    process = SimpleNamespace(stdout=reader, stdin=stdin, returncode=0, communicate=AsyncMock())
    monkeypatch.setattr(backend, '_validate_daemon', AsyncMock())
    monkeypatch.setattr(backend, '_docker', AsyncMock(return_value=b'id'))
    monkeypatch.setattr(backend, '_spawn', AsyncMock(return_value=process))
    remove = AsyncMock()
    monkeypatch.setattr(backend, '_remove', remove)

    with pytest.raises(RuntimeError, match='подтвердить запуск'):
        async with backend.open(b'print(1)'):
            pytest.fail('Песочница не подтвердила рантайм')

    stdin.write.assert_not_called()
    remove.assert_awaited_once()


@pytest.mark.asyncio
async def test_ready_endpoint_checks_broker_and_runner(monkeypatch):
    monkeypatch.setattr(main.app.state, 'rabbit', SimpleNamespace(ready=True), raising=False)
    runner = SimpleNamespace(ready=AsyncMock(return_value=True))
    monkeypatch.setattr(main.app.state, 'runner', runner, raising=False)

    async with AsyncClient(transport=ASGITransport(app=main.app), base_url='http://runner') as client:
        assert (await client.get('/readyz')).status_code == 200
        runner.ready.return_value = False
        assert (await client.get('/readyz')).status_code == 503
        main.app.state.rabbit.ready = False
        runner.ready.return_value = True
        assert (await client.get('/readyz')).status_code == 503
