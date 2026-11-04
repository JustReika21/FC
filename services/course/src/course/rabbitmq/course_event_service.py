from course.rabbitmq.course_event_repository import CourseEventRepository


class CourseEventService:
    def __init__(self, repo: CourseEventRepository):
        self.repo = repo
        self.db = repo.db

    async def update_total_lessons(self, course_id: int, total: int) -> int:
        result = await self.repo.update_total_lessons(course_id, total)
        await self.db.commit()
        return result
