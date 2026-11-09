from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson, UserLessonComplete


class LessonAccessRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_course_id(self, lesson_id: int) -> int | None:
        stmt = select(Lesson.course_id).where(Lesson.id == lesson_id)
        return await self.db.scalar(stmt)

    async def get_lesson_data(self, lesson_id: int) -> Lesson | None:
        stmt = select(Lesson).where(Lesson.id == lesson_id)
        return await self.db.scalar(stmt)

    async def get_total_completed_lessons(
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
        return await self.db.scalar(stmt)
