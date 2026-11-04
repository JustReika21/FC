from lesson.rabbitmq.event_repository import LessonEventRepository


class LessonEventService:
    def __init__(self, repo: LessonEventRepository):
        self.repo = repo
        self.db = self.repo.db

    async def delete_lessons_by_course_id(self, course_id: int) -> None:
        await self.repo.delete_lessons_by_course_id(course_id)
        await self.db.commit()
