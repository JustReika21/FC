from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy import update

from course.database.models import Course


class CourseEventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def update_total_lessons(self, course_id: int, total: int) -> int:
        stmt = (
            update(Course)
            .where(
                Course.id == course_id,
            )
            .values(total_lessons=Course.total_lessons+total)
            .returning(total)
        )
        return await self.db.scalar(stmt)
