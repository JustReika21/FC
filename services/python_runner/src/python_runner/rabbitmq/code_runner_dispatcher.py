import json

import aio_pika

from python_runner.rabbitmq.event_service import PythonRunnerEventService


class PythonRunnerDispatcher:
    def __init__(self, event_service: PythonRunnerEventService):
        self.event_service = event_service
        self.handlers = {
            'submission.created.python': self.handle_submission_created,
        }

    async def dispatch(self, message: aio_pika.IncomingMessage) -> None:
        callback = self.handlers.get(message.routing_key)
        data = json.loads(message.body)

        if callback is None:
            return

        await callback(data)

    async def handle_submission_created(self, data: dict) -> None:
        await self.event_service.handle_submission_created(data)
