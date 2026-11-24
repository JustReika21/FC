import asyncio
import os

import pytest
from microsandbox import Sandbox, SandboxNotFoundError

from python_runner.execution.code_runner import PythonCodeRunner
from python_runner.execution.microsandbox_backend import MicrosandboxBackend


pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.skipif(os.getenv('RUN_MICROSANDBOX_TESTS') != '1', reason='Requires a native hypervisor'),
]


@pytest.mark.parametrize(('source', 'stdin', 'expected', 'status'), [
    ('print(int(input()) + 1)', '41\n', '42\n', 'accepted'),
    ('print(0)', '', '1', 'wrong_answer'),
    ('def', '', '', 'compilation_error'),
    ('raise ValueError("private")', '', '', 'runtime_error'),
    ('while True: pass', '', '', 'time_limit_exceeded'),
    ('print("x" * 100_000)', '', '', 'runtime_error'),
    ('import math\nfrom collections import Counter\nprint(math.isqrt(81) + Counter("aa")["a"])', '', '11\n', 'accepted'),
    ('import os', '', '', 'compilation_error'),
    ('from subprocess import run', '', '', 'compilation_error'),
    ('import socket', '', '', 'compilation_error'),
    ('import pip', '', '', 'compilation_error'),
])
async def test_real_vm_verdict(source, stdin, expected, status):
    verdict = await PythonCodeRunner().run(source, [{'position': 1, 'input': stdin, 'output': expected}])
    assert verdict.status == status
    assert verdict.failed_test_position == (None if status in ('accepted', 'compilation_error') else 1)
    if status in ('accepted', 'wrong_answer') or source.startswith('raise '):
        assert verdict.memory_bytes > 0


async def test_guest_stdin_preserves_bytes_across_separate_tests():
    source = 'print(len(input().encode()))'
    verdict = await PythonCodeRunner().run(source, [
        {'position': 1, 'input': 'x' * 256_000, 'output': '256000\n'},
        {'position': 2, 'input': 'ж', 'output': '2\n'},
    ])
    assert (verdict.status, verdict.total_passed) == ('accepted', 2)


async def test_memory_reports_peak_resident_bytes_of_python_process():
    runner = PythonCodeRunner()
    test = [{'position': 1, 'input': '', 'output': ''}]
    baseline = await runner.run('pass', test)
    allocation = await runner.run('data = bytearray(b"x") * (24 * 1024 * 1024)', test)
    assert baseline['status'] == allocation['status'] == 'accepted'
    assert allocation['memory_bytes'] - baseline['memory_bytes'] >= 16 * 1024 * 1024


async def test_vm_is_unprivileged_and_cannot_see_host_files_or_network(tmp_path):
    marker = tmp_path / 'host-marker'
    marker.write_text('host-only')
    source = f'''
import os
import socket
assert os.getuid() != 0
assert not os.path.exists({str(marker)!r})
try:
    socket.create_connection(('192.0.2.1', 443), timeout=0.25)
except OSError:
    pass
else:
    raise AssertionError('Unexpected network access')
with open('/tmp/python-judge-marker', 'w') as marker:
    marker.write('private')
'''
    backend = MicrosandboxBackend()
    # These are trusted test probes of VM isolation, outside the submission policy.
    async with backend.open(b'') as sandbox:
        assert (await sandbox._execute(source, b'')).exit_code == 0
    source = "import os\nassert not os.path.exists('/tmp/python-judge-marker')"
    async with backend.open(b'') as sandbox:
        assert (await sandbox._execute(source, b'')).exit_code == 0


async def test_cancelled_vm_is_removed():
    running = asyncio.get_running_loop().create_future()

    async def run():
        async with MicrosandboxBackend().open(b'while True: pass') as sandbox:
            running.set_result(await sandbox.sandbox.name)
            await sandbox.run(b'')

    task = asyncio.create_task(run())
    try:
        name = await asyncio.wait_for(running, timeout=30)
    finally:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    with pytest.raises(SandboxNotFoundError):
        await Sandbox.get(name)
