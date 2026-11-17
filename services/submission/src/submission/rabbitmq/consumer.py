from aio_pika import IncomingMessage
from aio_pika.abc import AbstractQueue

from submission.dependencies import session_context, \
    create_submission_dispatcher


class Consumer:
    def __init__(self,queue: AbstractQueue):
        self.queue = queue
        self._consumer: str | None = None

    async def start(self) -> None:
        self._consumer = await self.queue.consume(self._handle_message)

    async def stop(self) -> None:
        if self._consumer:
            await self.queue.cancel(self._consumer)

    async def _handle_message(self, message: IncomingMessage) -> None:
        async with message.process():
            async with session_context() as session:
                dispatcher = create_submission_dispatcher(session)
                await dispatcher.dispatch(message)

