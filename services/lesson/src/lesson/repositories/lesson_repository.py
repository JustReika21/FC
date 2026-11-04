from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from lesson.database.models import Lesson, UserLessonComplete


class LessonRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_lesson(self, lesson: Lesson) -> Lesson:
        self.db.add(lesson)
        return lesson

    async def get_full_lesson(self, lesson_id: int, course_id: int) -> Lesson | None:
        stmt = (
            select(Lesson)
            .where(
                Lesson.id == lesson_id,
                Lesson.course_id == course_id,
            )
            .options(selectinload(Lesson.contents))
        )
        return await self.db.scalar(stmt)

    async def get_lesson_position(self, lesson_id: int) -> int | None:
        stmt = (
            select(Lesson.position)
            .where(Lesson.id == lesson_id)
        )
        return await self.db.scalar(stmt)

    async def get_total_completed_lessons(
            self,
            course_id: int,
            user_id: int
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

    def user_lesson_complete(self, completed_lesson: UserLessonComplete) -> UserLessonComplete:
        self.db.add(completed_lesson)
        return completed_lesson
