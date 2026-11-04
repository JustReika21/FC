from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy import update

from course.database.models import Course, Enrollment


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

    async def increment_completed_lessons(self, course_id: int, user_id: int) -> int | None:
        stmt = (
            update(Enrollment)
            .where(
                Enrollment.course_id == course_id,
                Enrollment.user_id == user_id
            )
            .values(completed_lessons=Enrollment.completed_lessons + 1)
            .returning(Enrollment.completed_lessons)
        )
        return await self.db.scalar(stmt)
