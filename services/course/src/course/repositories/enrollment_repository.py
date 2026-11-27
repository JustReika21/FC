from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.models import Enrollment, Course
from course.schemas.schemas import EnrollmentProgressData, CurrentUser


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

    async def get_total_total_completed_lessons(self, course_id: int, user_id: int) -> int:
        stmt = (
            select(Enrollment.completed_lessons)
            .where(
                Enrollment.course_id == course_id,
                Enrollment.user_id == user_id
            )
        )
        return await self.db.scalar(stmt) or 0

    async def get_enrollment_progress_data(
            self,
            course_id: int,
            user_id: int
    ) -> EnrollmentProgressData | None:
        stmt = (
            select(
                Enrollment.completed_lessons,
                Course.total_lessons
            )
            .join(
                Course,
                Course.id == Enrollment.course_id
            )
            .where(
                Enrollment.course_id == course_id,
                Enrollment.user_id == user_id
            )
        )

        result = await self.db.execute(stmt)
        row = result.one_or_none()

        if row is None:
            return None

        return EnrollmentProgressData(
            completed_lessons=row.completed_lessons,
            total_lessons=row.total_lessons,
        )
