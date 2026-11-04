from sqlalchemy import Sequence, select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from lesson.database.models import Lesson


class LessonRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_lesson(self, lesson: Lesson) -> Lesson:
        self.db.add(lesson)
        return lesson

    async def get_lessons(self, course_id: int) -> Sequence[Lesson]:
        stmt = (
            select(Lesson)
            .where(Lesson.course_id == course_id)
            .order_by(Lesson.position)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_full_lesson(self, lesson_id: int) -> Lesson | None:
        stmt = (
            select(Lesson)
            .where(Lesson.id == lesson_id)
            .options(selectinload(Lesson.contents))
        )
        return await self.db.scalar(stmt)

    async def delete_lesson(self, lesson_id: int, course_id: int) -> int | None:
        stmt = (
            delete(Lesson)
            .where(
                Lesson.id == lesson_id,
                Lesson.course_id == course_id,
            )
            .returning(Lesson.id)
        )
        return await self.db.scalar(stmt)
