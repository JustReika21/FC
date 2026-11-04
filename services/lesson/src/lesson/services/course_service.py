from typing import List

from lesson.repositories.course_repository import CourseRepository
from lesson.schemas.schemas import LessonPreview


class CourseService:
    def __init__(self, repo: CourseRepository):
        self.repo = repo
        self.db = self.repo.db

    async def get_lessons(self, course_id: int) -> List[LessonPreview]:
        lessons = await self.repo.get_lessons(course_id)
        validated_lessons = [
            LessonPreview.model_validate(lesson)
            for lesson in lessons
        ]
        return validated_lessons

    async def get_total_lessons(self, course_id: int) -> int:
        total_lessons = await self.repo.get_total_lessons(course_id)
        return total_lessons

    async def get_completed_lessons_count(
            self,
            course_id: int,
            user_id: int,
    ) -> int:
        completed_lessons_count = await self.repo.get_completed_lessons_count(
            course_id, user_id
        )
        return completed_lessons_count
