import json
import aio_pika

from lesson.rabbitmq.event_service import LessonEventService


class LessonDispatcher:
    def __init__(self, event_service: LessonEventService):
        self.event_service = event_service
        self.handlers = {
            'course.deleted': self.handle_course_deleted,
        }

    async def dispatch(self, message: aio_pika.IncomingMessage) -> None:
        callback = self.handlers.get(message.routing_key)
        data = json.loads(message.body)

        if callback is None:
            return

        await callback(data)

    async def handle_course_deleted(self, data: dict) -> None:
        await self.event_service.delete_lessons_by_course_id(data.get('course_id'))
