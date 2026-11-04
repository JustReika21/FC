import json
import aio_pika

from course.rabbitmq.course_event_service import CourseEventService


class CourseDispatcher:
    def __init__(self, course_service: CourseEventService):
        self.course_service = course_service
        self.handlers = {
            'lesson.created': self.handle_lesson_created,
            'lesson.deleted': self.handle_lesson_deleted,
            'lesson.completed': self.handle_lesson_completed,
        }

    async def dispatch(self, message: aio_pika.IncomingMessage) -> None:
        callback = self.handlers.get(message.routing_key)
        data = json.loads(message.body)

        if callback is None:
            return

        await callback(data)

    async def handle_lesson_created(self, data: dict) -> None:
        await self.course_service.update_total_lessons(
            data.get('course_id'),
            1
        )

    async def handle_lesson_deleted(self, data: dict) -> None:
        await self.course_service.update_total_lessons(
            data.get('course_id'),
            -1
        )

    async def handle_lesson_completed(self, data: dict) -> None:
        await self.course_service.increment_completed_lessons(
            data.get('course_id'),
            data.get('user_id')
        )
