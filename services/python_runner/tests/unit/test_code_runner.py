import asyncio
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest

from python_runner.execution.code_runner import PythonCodeRunner
from python_runner.execution.microsandbox_backend import OutputLimitExceeded
from python_runner.schemas.schemas import ProcessResult
from python_runner.settings import settings


class FakeBackend:
    def __init__(self, outputs=()):
        self.session = AsyncMock()
        self.session.compile.return_value = None
        self.session.run.side_effect = outputs
        self.source = None
        self.closed = False

    @asynccontextmanager
    async def open(self, source):
        self.source = source
        try:
            yield self.session
        finally:
            self.closed = True


@pytest.mark.asyncio
async def test_hidden_answers_stay_outside_vm_and_first_failure_stops_judging():
    backend = FakeBackend([
        ProcessResult(exit_code=0, stdout=b' yes\n', memory_bytes=9_000),
        ProcessResult(exit_code=0, stdout=b' hello\n', memory_bytes=8_000),
    ])
    verdict = await PythonCodeRunner(backend).run('print(input())', [
        {'id': 15, 'position': 1, 'input': 'first', 'output': ' yes\n'},
        {'id': 16, 'position': 100, 'input': '   hello    ', 'output': 'hello\n'},
        {'id': 17, 'position': 101, 'input': 'third', 'output': 'unused'},
    ])

    assert verdict.status == 'wrong_answer'
    assert verdict.total_passed == 1
    assert verdict.failed_test_position == 100
    assert verdict.wrong_answer_details.model_dump() == {
        'input': '   hello    ',
        'expected_output': 'hello\n',
        'actual_output': ' hello\n',
    }
    assert verdict.memory_bytes == 9_000
    assert verdict.error_message == 'Вывод не совпал с ожидаемым'
    assert backend.source == b'print(input())'
    assert [call.kwargs for call in backend.session.run.await_args_list] == [
        {'call_solve': False}, {'call_solve': False},
    ]
    assert [call.args[0] for call in backend.session.run.await_args_list] == [
        b'first', b'   hello    ',
    ]
    assert backend.closed


@pytest.mark.asyncio
@pytest.mark.parametrize(('stdout', 'status', 'actual'), [
    (b'hello\n', 'accepted', None),
    (b'hello', 'accepted', None),
    (b'hello\n\n', 'wrong_answer', 'hello\n\n'),
    (b'hello \n', 'wrong_answer', 'hello \n'),
    (b'', 'wrong_answer', ''),
    (b'\xff', 'wrong_answer', None),
])
async def test_stdout_comparison_ignores_one_final_newline(stdout, status, actual):
    backend = FakeBackend([ProcessResult(exit_code=0, stdout=stdout)])
    verdict = await PythonCodeRunner(backend).run(
        'pass', [{'position': 1, 'input': '', 'output': 'hello\n'}],
    )

    assert verdict.status == status
    if status == 'accepted':
        assert verdict.wrong_answer_details is None
        assert verdict.failed_test_position is None
    else:
        assert verdict.wrong_answer_details.actual_output == actual


@pytest.mark.asyncio
async def test_print_output_matches_expected_without_final_newline():
    backend = FakeBackend([ProcessResult(exit_code=0, stdout=b'hello\n')])
    verdict = await PythonCodeRunner(backend).run(
        "print('hello')", [{'position': 1, 'input': 'hello', 'output': 'hello'}],
    )

    assert verdict.status == 'accepted'


@pytest.mark.asyncio
async def test_solve_receives_named_arguments_and_compares_json_return():
    backend = FakeBackend([ProcessResult(exit_code=0, stdout=b'{"a": true, "z": [1, 2, 3]}\n')])
    verdict = await PythonCodeRunner(backend).run('def solve(**kwargs): pass', [{
        'position': 1,
        'input': ' arr = [1, 2, 3, 4 , 5],\n limit = 3, label = "a,b=c", options = {"x": null}',
        'output': '{"z":[1,2,3], "a":true}',
    }])

    assert verdict.status == 'accepted'
    assert verdict.total_passed == 1
    backend.session.run.assert_awaited_once_with(
        b'{"arr":[1,2,3,4,5],"limit":3,"label":"a,b=c","options":{"x":null}}', call_solve=True,
    )


@pytest.mark.asyncio
async def test_solve_reports_original_test_case_on_wrong_answer():
    backend = FakeBackend([ProcessResult(exit_code=0, stdout=b'[1, 2]\n')])
    verdict = await PythonCodeRunner(backend).run('def solve(arr, limit): return arr[:2]', [{
        'position': 4, 'input': 'arr = [1, 2, 3], limit = 3', 'output': '[1,2,3]',
    }])

    assert verdict.status == 'wrong_answer'
    assert verdict.failed_test_position == 4
    assert verdict.wrong_answer_details.model_dump() == {
        'input': 'arr = [1, 2, 3], limit = 3',
        'expected_output': '[1,2,3]',
        'actual_output': '[1, 2]\n',
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(('input_text', 'output'), [
    ('limit = 1 + 2', '3'),
    ('limit = 1, limit = 2', '2'),
    ('arr = [1, 2],', '[]'),
    ('limit = NaN', '1'),
    ('limit = 1', 'Infinity'),
    ('limit = 1', 'text without JSON quotes'),
])
async def test_invalid_function_case_is_rejected_before_starting_vm(input_text, output):
    backend = FakeBackend()
    verdict = await PythonCodeRunner(backend).run('def solve(limit): return limit', [{
        'position': 1, 'input': input_text, 'output': output,
    }])

    assert verdict.status == 'system_error'
    assert backend.source is None


@pytest.mark.asyncio
async def test_timeout_closes_vm(monkeypatch):
    monkeypatch.setattr(settings, 'PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS', 0.01)
    backend = FakeBackend()

    async def never_finishes(_, *, call_solve):
        await asyncio.Future()

    backend.session.run.side_effect = never_finishes
    verdict = await PythonCodeRunner(backend).run('pass', [{'position': 3, 'input': '', 'output': ''}])
    assert verdict.status == 'time_limit_exceeded'
    assert verdict.failed_test_position == 3
    assert backend.closed


@pytest.mark.asyncio
async def test_output_limit_maps_to_existing_submission_status():
    backend = FakeBackend([OutputLimitExceeded()])
    verdict = await PythonCodeRunner(backend).run('pass', [{'position': 3, 'input': '', 'output': ''}])
    assert verdict.status == 'runtime_error'
    assert verdict.failed_test_position == 3
    assert verdict.wrong_answer_details is None
    assert backend.closed


@pytest.mark.asyncio
async def test_cancelled_job_closes_vm_and_propagates_cancellation():
    backend = FakeBackend()
    running = asyncio.Event()

    async def never_finishes(_, *, call_solve):
        running.set()
        await asyncio.Future()

    backend.session.run.side_effect = never_finishes
    task = asyncio.create_task(PythonCodeRunner(backend).run('pass', [{'position': 3, 'input': '', 'output': ''}]))
    await asyncio.wait_for(running.wait(), timeout=1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert backend.closed
