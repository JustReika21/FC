import os
import sys

import pytest

from python_runner.execution.code_runner import PythonCodeRunner
from python_runner.execution.gvisor_backend import GVisorBackend


pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.skipif(
        sys.platform != 'linux' or os.environ.get('RUN_GVISOR_TESTS') != '1',
        reason='Требуется отдельный Linux Docker в режиме rootless с настроенным gVisor',
    ),
]


async def test_gvisor_accepts_and_rejects_real_submissions():
    runner = PythonCodeRunner(GVisorBackend())
    await runner.check_runtime()
    assert await runner.ready()

    tests = [{'position': 1, 'input': 'x = 2', 'output': '4'}]
    correct = await runner.run('def solve(x): return x * 2', tests)
    incorrect = await runner.run('def solve(x): return x', tests)

    assert correct.status == 'accepted'
    assert correct.memory_bytes > 0
    assert incorrect.status == 'wrong_answer'
    assert incorrect.failed_test_position == 1
