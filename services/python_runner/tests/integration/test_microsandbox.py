import asyncio
import os

import pytest
from microsandbox import Sandbox, SandboxNotFoundError

from python_runner.execution import microsandbox_backend
from python_runner.execution.code_runner import PythonCodeRunner
from python_runner.execution.microsandbox_backend import MicrosandboxBackend, MicrosandboxSession
from python_runner.settings import settings


pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.skipif(os.getenv('RUN_MICROSANDBOX_TESTS') != '1', reason='Requires a native hypervisor'),
]


@pytest.mark.parametrize(('source', 'stdin', 'expected', 'status'), [
    ('print(int(input()) + 1)', '41\n', '42\n', 'accepted'),
    (
        'def solve(limit, arr):\n    print("Проверка")\n    return arr[:limit]',
        'arr = [1, 2, 3, 4, 5], limit = 3', '[1,2,3]', 'accepted',
    ),
    ('def solve(x):\n    print(x)\n    return None', 'x = 42', '42', 'wrong_answer'),
    ('def solve(x): return x', 'limit = 3', '3', 'runtime_error'),
    ('pass', 'limit = 3', '3', 'runtime_error'),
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


async def test_stdin_cases_share_imports_but_get_fresh_globals():
    source = '''
from decimal import getcontext

try:
    previous
except NameError:
    previous = input()
else:
    raise AssertionError
getcontext().prec += 1
print(previous, getcontext().prec)
'''
    verdict = await PythonCodeRunner().run(source, [
        {'position': 1, 'input': 'first', 'output': 'first 29'},
        {'position': 2, 'input': 'second', 'output': 'second 30'},
    ])

    assert (verdict.status, verdict.total_passed) == ('accepted', 2)


async def test_function_cases_share_one_interpreter_per_submission(monkeypatch):
    start_supervisor = MicrosandboxSession._start_supervisor
    launches = 0

    async def count_launch(session):
        nonlocal launches
        launches += 1
        return await start_supervisor(session)

    monkeypatch.setattr(MicrosandboxSession, '_start_supervisor', count_launch)
    source = '''
calls = []

def solve(x, y):
    calls.append(1)
    assert len(calls) == x + 1
    return x + y
'''
    cases = [
        {'position': i + 1, 'input': f'x = {i}, y = {i + 1}', 'output': str(2 * i + 1)}
        for i in range(351)
    ]
    runner = PythonCodeRunner()
    verdict = await runner.run(source, cases)
    next_submission = await runner.run(source, cases[:1])

    assert (verdict.status, verdict.total_passed) == ('accepted', 351)
    assert (next_submission.status, next_submission.total_passed) == ('accepted', 1)
    assert launches == 2


@pytest.mark.parametrize(('source', 'expected_suffix'), [
    ('print("y" * 40_000)\nprint(len(input()))', '256000\n'),
    ('print("y" * 40_000)', ''),
])
async def test_large_guest_output_can_precede_reading_stdin(source, expected_suffix):
    verdict = await PythonCodeRunner().run(source, [{
        'position': 1, 'input': 'x' * 256_000, 'output': 'y' * 40_000 + '\n' + expected_suffix,
    }])

    assert verdict.status == 'accepted'


async def test_output_limit_counts_both_streams_per_case(monkeypatch):
    monkeypatch.setattr(settings, 'PYTHON_RUNNER_MAX_OUTPUT_BYTES', 1024)
    source = 'def solve(n):\n    print("x" * n)\n    return "y" * 500'
    expected = '"' + 'y' * 500 + '"'
    verdict = await PythonCodeRunner().run(source, [
        {'position': 1, 'input': 'n = 520', 'output': expected},
        {'position': 2, 'input': 'n = 520', 'output': expected},
        {'position': 3, 'input': 'n = 521', 'output': expected},
    ])

    assert verdict.status == 'runtime_error'
    assert verdict.total_passed == 2
    assert verdict.failed_test_position == 3
    assert verdict.error_message == 'Превышен лимит объёма вывода'


async def test_solve_timeout_after_passing_an_earlier_case(monkeypatch):
    monkeypatch.setattr(settings, 'PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS', 1.0)
    source = 'def solve(n):\n    while n: pass\n    return n'
    verdict = await PythonCodeRunner().run(source, [
        {'position': 1, 'input': 'n = 0', 'output': '0'},
        {'position': 8, 'input': 'n = 1', 'output': '1'},
    ])

    assert verdict.status == 'time_limit_exceeded'
    assert verdict.total_passed == 1
    assert verdict.failed_test_position == 8


async def test_memory_reports_peak_resident_bytes_of_python_process():
    runner = PythonCodeRunner()
    test = [{'position': 1, 'input': '', 'output': ''}]
    baseline = await runner.run('pass', test)
    allocation = await runner.run('data = bytearray(b"x") * (24 * 1024 * 1024)', test)
    assert baseline.status == allocation.status == 'accepted'
    assert allocation.memory_bytes - baseline.memory_bytes >= 16 * 1024 * 1024


async def test_vm_is_unprivileged_and_cannot_see_host_files_or_network(tmp_path, monkeypatch):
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
    worker = microsandbox_backend.WORKER_SOURCE.replace(
        'compiled = compile_submission(source)', "compiled = compile(source, '<probe>', 'exec')",
    ).replace(
        'exec(compiled, submission_namespace())', "exec(compiled, {'__name__': '__main__'})",
    )
    monkeypatch.setattr(microsandbox_backend, 'WORKER_SOURCE', worker)
    async with backend.open(source.encode()) as sandbox:
        assert (await sandbox.run(b'')).exit_code == 0
    source = "import os\nassert not os.path.exists('/tmp/python-judge-marker')"
    async with backend.open(source.encode()) as sandbox:
        assert (await sandbox.run(b'')).exit_code == 0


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
