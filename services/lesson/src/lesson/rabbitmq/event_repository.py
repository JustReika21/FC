from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson


class LessonEventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def delete_lessons_by_course_id(self, course_id: int):
        stmt = delete(Lesson).where(Lesson.course_id == course_id)
        return await self.db.execute(stmt)
