from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson, LessonContent


class LessonContentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_lesson_content(self, content: LessonContent) -> LessonContent:
        self.db.add(content)
        return content

    async def get_course_id_by_lesson_id(self, lesson_id: int) -> int | None:
        stmt = select(Lesson.course_id).where(Lesson.id == lesson_id)
        return await self.db.scalar(stmt)

    async def delete_lesson_content(
            self,
            content_id: int,
            lesson_id: int,
    ) -> int | None:
        stmt = (
            delete(LessonContent)
            .where(
                LessonContent.id == content_id,
                LessonContent.lesson_id == lesson_id,
            )
            .returning(LessonContent.id)
        )
        return await self.db.scalar(stmt)
