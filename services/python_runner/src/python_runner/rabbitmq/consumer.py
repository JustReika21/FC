from aio_pika import IncomingMessage
from aio_pika.abc import AbstractQueue



class Consumer:
    def __init__(self, queue: AbstractQueue, dispatcher_factory):
        self.queue = queue
        self.dispatcher_factory = dispatcher_factory
        self._consumer: str | None = None

    async def start(self) -> None:
        self._consumer = await self.queue.consume(self._handle_message)

    async def stop(self) -> None:
        if self._consumer:
            await self.queue.cancel(self._consumer)

    async def _handle_message(self, message: IncomingMessage) -> None:
        async with message.process():
            dispatcher = self.dispatcher_factory()
            await dispatcher.dispatch(message)
