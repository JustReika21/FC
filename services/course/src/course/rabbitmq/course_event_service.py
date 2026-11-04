from course.exc.exceptions import EnrollmentNotFoundError
from course.rabbitmq.course_event_repository import CourseEventRepository


class CourseEventService:
    def __init__(self, repo: CourseEventRepository):
        self.repo = repo
        self.db = repo.db

    async def update_total_lessons(self, course_id: int, total: int) -> int:
        result = await self.repo.update_total_lessons(course_id, total)
        await self.db.commit()
        return result

    async def increment_completed_lessons(self, course_id: int, user_id: int) -> int:
        progress = await self.repo.increment_completed_lessons(course_id, user_id)
        if progress is None:
            raise EnrollmentNotFoundError('Запись на курс не найдена')
        await self.db.commit()
        return progress
