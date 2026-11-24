from unittest.mock import Mock

import pytest

from python_runner import main
from python_runner.settings import settings


@pytest.mark.asyncio
async def test_disabled_runner_does_not_subscribe_to_submissions(monkeypatch):
    monkeypatch.setattr(settings, 'PYTHON_RUNNER_EXECUTION_ENABLED', False)
    rabbit = Mock()
    runner = Mock()
    monkeypatch.setattr(main, 'RabbitMQ', rabbit)
    monkeypatch.setattr(main, 'PythonCodeRunner', runner)

    async with main.lifespan(main.app):
        pass

    rabbit.assert_not_called()
    runner.assert_not_called()
