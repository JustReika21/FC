from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson
from stubs.lesson_repository_stub import DEFAULT_MULTIPLE_VALUE


class CourseRepositoryStub:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_lessons(self, course_id: int) -> Sequence[Lesson]:
        if course_id == 1:
            return [
                Lesson(id=i, course_id=1, title=f'test {i}', position=i)
                for i in range(1, DEFAULT_MULTIPLE_VALUE + 1)
            ]
        return []

    async def get_total_lessons(self, course_id: int) -> int:
        if course_id == 1:
            return DEFAULT_MULTIPLE_VALUE
        return 0

    async def get_completed_lessons_count(
            self,
            course_id: int,
            user_id: int,
    ) -> int:
        if course_id == 1 and user_id == 1:
            return DEFAULT_MULTIPLE_VALUE
        return 0
