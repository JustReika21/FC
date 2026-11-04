from sqlalchemy.ext.asyncio import AsyncSession

from course.database.models import Enrollment
from stubs.course_repository_stub import DEFAULT_MULTIPLE_VALUE

from course.schemas.schemas import EnrollmentProgressData


class EnrollmentRepositoryStub:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.completed_lessons = 0
        self.total_lessons = DEFAULT_MULTIPLE_VALUE

    def create_enrollment(self, enrollment: Enrollment) -> Enrollment:
        enrollment.id = 1
        return enrollment

    async def is_user_enrolled(self, course_id: int, user_id: int) -> bool:
        if (course_id == 1) and (user_id == 1):
            return True
        return False

    async def get_enrollment_progress_data(self, course_id: int, user_id: int) -> EnrollmentProgressData | None:
        if (course_id == 1) and (user_id == 1):
            return EnrollmentProgressData(
                completed_lessons=self.completed_lessons,
                total_lessons=self.total_lessons,
            )
        return None