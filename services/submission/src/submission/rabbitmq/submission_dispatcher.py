import json

import aio_pika

from submission.rabbitmq.event_service import SubmissionEventService


class SubmissionDispatcher:
    def __init__(self, event_service: SubmissionEventService):
        self.event_service = event_service
        self.handlers = {
            'lesson.deleted': self.handle_lesson_deleted,
        }

    async def dispatch(self, message: aio_pika.IncomingMessage) -> None:
        callback = self.handlers.get(message.routing_key)
        data = json.loads(message.body)

        if callback is None:
            return

        await callback(data)

    async def handle_lesson_deleted(self, data: dict) -> None:
        await self.event_service.delete_submissions_by_lesson_id(int(data.get('lesson_id')))
