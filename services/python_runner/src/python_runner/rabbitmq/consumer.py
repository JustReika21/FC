from aio_pika import IncomingMessage
from aio_pika.abc import AbstractQueue

from python_runner.rabbitmq.code_runner_dispatcher import PythonRunnerDispatcher


class Consumer:
    def __init__(self, queue: AbstractQueue, dispatcher: PythonRunnerDispatcher):
        self.queue = queue
        self.dispatcher = dispatcher
        self._consumer: str | None = None

    async def start(self) -> None:
        self._consumer = await self.queue.consume(self._handle_message)

    async def stop(self) -> None:
        if self._consumer is not None:
            await self.queue.cancel(self._consumer)

    async def _handle_message(self, message: IncomingMessage) -> None:
        async with message.process(requeue=True, reject_on_redelivered=True):
            await self.dispatcher.dispatch(message)
