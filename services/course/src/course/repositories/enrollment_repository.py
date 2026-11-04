from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.models import Enrollment


class EnrollmentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_enrollment(self, enrollment: Enrollment) -> Enrollment:
        self.db.add(enrollment)
        return enrollment

    async def is_user_enrolled(self, course_id: int, user_id: int) -> bool:
        stmt = select(
            select(Enrollment.id)
            .where(
                Enrollment.course_id == course_id,
                Enrollment.user_id == user_id
            )
            .exists()
        )
        return await self.db.scalar(stmt)

    async def increment_progress(self, course_id: int, user_id: int) -> int | None:
        stmt = (
            update(Enrollment)
            .where(
                Enrollment.course_id == course_id,
                Enrollment.user_id == user_id
            )
            .values(progress=Enrollment.progress + 1)
            .returning(Enrollment.progress)
        )
        return await self.db.scalar(stmt)

    async def get_enrollment_progress(self, course_id: int, user_id: int) -> int | None:
        stmt = (
            select(Enrollment.progress)
            .where(
                Enrollment.course_id == course_id,
                Enrollment.user_id == user_id
            )
        )
        return await self.db.scalar(stmt)
