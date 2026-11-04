from sqlalchemy.ext.asyncio import AsyncSession

from course.database.models import Enrollment


class EnrollmentRepositoryStub:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.progress = 0

    def create_enrollment(self, enrollment: Enrollment) -> Enrollment:
        enrollment.id = 1
        return enrollment

    async def is_user_enrolled(self, course_id: int, user_id: int) -> bool:
        if (course_id == 1) and (user_id == 1):
            return True
        return False

    async def increment_progress(self, course_id: int, user_id: int) -> int | None:
        if (course_id == 1) and (user_id == 1):
            self.progress += 1
            return self.progress
        return None

    async def get_enrollment_progress(self, course_id: int, user_id: int) -> int | None:
        if (course_id == 1) and (user_id == 1):
            return self.progress
        return None