from unittest.mock import AsyncMock

import pytest
from aio_pika.message import ProcessContext

from python_runner.rabbitmq.consumer import Consumer


def delivery(redelivered=False):
    message = AsyncMock(redelivered=redelivered)
    message.process = lambda **options: ProcessContext(message, ignore_processed=False, **options)
    return message


@pytest.mark.asyncio
async def test_ack_waits_for_dispatch_to_finish():
    message = delivery()
    dispatcher = AsyncMock()

    async def dispatch(received):
        assert received is message
        message.ack.assert_not_awaited()

    dispatcher.dispatch.side_effect = dispatch
    await Consumer(None, dispatcher)._handle_message(message)
    message.ack.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize('redelivered', [False, True])
async def test_failure_is_requeued_once(redelivered):
    message = delivery(redelivered)
    dispatcher = AsyncMock()
    dispatcher.dispatch.side_effect = RuntimeError('publish failed')

    with pytest.raises(RuntimeError, match='publish failed'):
        await Consumer(None, dispatcher)._handle_message(message)

    message.ack.assert_not_awaited()
    message.reject.assert_awaited_once_with(requeue=not redelivered)
