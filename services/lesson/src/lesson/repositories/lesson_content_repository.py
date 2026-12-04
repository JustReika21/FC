from sqlalchemy import delete, select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import LessonContent
from lesson.schemas.schemas import LessonContentUpdateRequest


class LessonContentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_max_lesson_content_position(self, lesson_id: int) -> int:
        stmt = (
            select(func.max(LessonContent.position))
            .where(LessonContent.lesson_id == lesson_id)
        )
        return await self.db.scalar(stmt) or 0

    def create_lesson_content(self, content: LessonContent) -> LessonContent:
        self.db.add(content)
        return content

    async def update_lesson_content(
            self,
            content_id: int,
            lesson_id: int,
            data: LessonContentUpdateRequest,
    ) -> LessonContent | None:
        values = data.model_dump(exclude_unset=True)
        stmt = (
            update(LessonContent)
            .where(LessonContent.id == content_id, LessonContent.lesson_id == lesson_id)
            .values(**values)
            .returning(LessonContent)
        )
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
