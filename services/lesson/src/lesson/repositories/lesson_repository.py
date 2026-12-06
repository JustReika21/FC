from sqlalchemy import select, delete, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from lesson.database.models import Lesson, LessonContent, LessonTestCase, UserLessonComplete
from lesson.schemas.schemas import LessonUpdateRequest


class LessonRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_max_lesson_position(self, course_id: int) -> int:
        stmt = (
            select(func.max(Lesson.position))
            .where(Lesson.course_id == course_id)
        )
        return await self.db.scalar(stmt) or 0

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

    async def is_user_completed_lesson(
            self,
            lesson_id: int,
            course_id: int,
            user_id: int
    ) -> bool:
        stmt = select(
            select(UserLessonComplete)
            .where(
                UserLessonComplete.lesson_id == lesson_id,
                UserLessonComplete.course_id == course_id,
                UserLessonComplete.user_id == user_id
            )
            .exists()
        )
        return await self.db.scalar(stmt)

    async def update_lesson(
        self, lesson_id: int, course_id: int, data: LessonUpdateRequest
    ) -> Lesson | None:
        values = data.model_dump(exclude_unset=True)
        stmt = (
            update(Lesson)
            .where(Lesson.id == lesson_id, Lesson.course_id == course_id)
            .values(**values)
            .returning(Lesson)
        )
        return await self.db.scalar(stmt)

    async def delete_lesson(self, lesson_id: int, course_id: int) -> int | None:
        stmt = (
            delete(Lesson)
            .where(Lesson.id == lesson_id, Lesson.course_id == course_id)
            .returning(Lesson.id)
        )
        return await self.db.scalar(stmt)

    def user_lesson_complete(self, completed_lesson: UserLessonComplete) -> UserLessonComplete:
        self.db.add(completed_lesson)
        return completed_lesson
