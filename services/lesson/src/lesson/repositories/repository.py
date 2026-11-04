from sqlalchemy import Sequence, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from lesson.database.models import Lesson
from lesson.schemas.schemas import LessonContent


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

    async def is_lesson_exist(self, lesson_id: int) -> bool:
        stmt = select(
            select(Lesson.id)
            .where(Lesson.id == lesson_id)
            .exists()
        )
        return await self.db.scalar(stmt)

    def create_lesson_content(self, content: LessonContent) -> LessonContent:
        self.db.add(content)
        return content

    async def get_full_lesson(self, lesson_id: int) -> Lesson | None:
        stmt = (
            select(Lesson)
            .where(Lesson.id == lesson_id)
            .options(selectinload(Lesson.contents))
        )
        return await self.db.scalar(stmt)
