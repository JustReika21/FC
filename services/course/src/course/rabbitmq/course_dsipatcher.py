import json
import aio_pika

from course.services.course_service import CourseService


class CourseDispatcher:
    def __init__(self, course_service: CourseService):
        self.course_service = course_service
        self.handlers = {
            'lesson.created': self.handle_lesson_created,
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
            data.get('total_lessons'),
        )
