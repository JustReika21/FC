from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from lesson.database.models import Lesson, LessonContent, LessonTestCase, UserLessonComplete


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

    async def delete_lesson(self, lesson_id: int, course_id: int) -> int | None:
        lesson_id_stmt = select(Lesson.id).where(
            Lesson.id == lesson_id,
            Lesson.course_id == course_id,
        )
        existing_lesson_id = await self.db.scalar(lesson_id_stmt)
        if existing_lesson_id is None:
            return None

        content_ids_stmt = select(LessonContent.id).where(
            LessonContent.lesson_id == lesson_id
        )
        content_ids = list((await self.db.scalars(content_ids_stmt)).all())
        if content_ids:
            await self.db.execute(
                delete(LessonTestCase).where(
                    LessonTestCase.lesson_content_id.in_(content_ids)
                )
            )
            await self.db.execute(
                delete(LessonContent).where(LessonContent.id.in_(content_ids))
            )

        await self.db.execute(
            delete(UserLessonComplete).where(
                UserLessonComplete.lesson_id == lesson_id,
                UserLessonComplete.course_id == course_id,
            )
        )

        delete_lesson_stmt = (
            delete(Lesson)
            .where(
                Lesson.id == lesson_id,
                Lesson.course_id == course_id,
            )
            .returning(Lesson.id)
        )
        return await self.db.scalar(delete_lesson_stmt)

    def user_lesson_complete(self, completed_lesson: UserLessonComplete) -> UserLessonComplete:
        self.db.add(completed_lesson)
        return completed_lesson
