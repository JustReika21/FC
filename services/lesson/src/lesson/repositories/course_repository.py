from sqlalchemy import Sequence, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson, UserLessonComplete


class CourseRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_lessons(self, course_id: int) -> Sequence[Lesson]:
        stmt = (
            select(Lesson)
            .where(Lesson.course_id == course_id)
            .order_by(Lesson.position)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_total_lessons(self, course_id: int) -> int:
        stmt = (
            select(func.count())
            .select_from(Lesson)
            .where(Lesson.course_id == course_id)
        )
        return await self.db.scalar(stmt) or 0

    async def get_completed_lessons_count(
            self,
            course_id: int,
            user_id: int,
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(UserLessonComplete)
            .where(
                UserLessonComplete.course_id == course_id,
                UserLessonComplete.user_id == user_id,
            )
        )
        return await self.db.scalar(stmt) or 0
