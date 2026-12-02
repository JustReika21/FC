from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from course.database.models import Enrollment
from course.exc.exceptions import EnrollmentCreationError, \
    EnrollmentNotFoundError, PermissionDenied
from course.repositories.enrollment_repository import EnrollmentRepository, ENROLLMENTS_PER_PAGE
from course.schemas.schemas import CurrentUser, EnrollmentResponse, \
    PaginatedUserEnrollments, UserEnrollmentsRead
from course.services.course_cover_storage import read_course_cover


class EnrollmentService:
    def __init__(self, repo: EnrollmentRepository):
        self.repo = repo
        self.db = self.repo.db

    async def create_enrollment(
            self,
            course_id: int,
            user: CurrentUser
    ) -> EnrollmentResponse:
        raw_enrollment = Enrollment(
            course_id=course_id,
            user_id=user.id,
        )
        enrollment = self.repo.create_enrollment(raw_enrollment)
        saved_enrollment = await self._save_enrollment(enrollment)

        validated_enrollment = EnrollmentResponse.model_validate(saved_enrollment)
        return validated_enrollment

    async def _save_enrollment(self, enrollment: Enrollment) -> Enrollment:
        try:
            await self.db.commit()
            await self.db.refresh(enrollment)
            return enrollment

        except IntegrityError:
            await self.db.rollback()
            raise EnrollmentCreationError('Ошибка записи на курс')

    async def get_user_enrollments(
            self,
            user_id: int,
            page: int,
    ) -> PaginatedUserEnrollments:
        total_enrollments = await self.repo.get_total_enrollments(user_id)
        pages = (total_enrollments + ENROLLMENTS_PER_PAGE - 1) // ENROLLMENTS_PER_PAGE
        enrollments = await self.repo.get_user_enrollments(user_id, page) if page <= pages else []

        courses = await run_in_threadpool(lambda: [
            UserEnrollmentsRead(
                id=enrollment.course.id,
                title=enrollment.course.title,
                cover=read_course_cover(enrollment.course.cover_filename),
                total_lessons=enrollment.course.total_lessons,
                lessons_completed=enrollment.completed_lessons,
            )
            for enrollment in enrollments
        ])

        return PaginatedUserEnrollments(
            courses=courses,
            total=total_enrollments,
            page=page,
            limit=ENROLLMENTS_PER_PAGE,
            pages=pages,
        )

    async def is_user_enrolled(self, course_id: int, user_id: int) -> bool:
        enrolled = await self.repo.is_user_enrolled(course_id, user_id)
        return bool(enrolled)

    async def get_total_completed_lessons(self, course_id: int, user: CurrentUser) -> int:
        total_completed = await self.repo.get_total_total_completed_lessons(course_id, user.id)

        return total_completed

    async def get_enrollment_progress(self, course_id: int, user: CurrentUser) -> float:
        data = await self.repo.get_enrollment_progress_data(course_id, user.id)

        if data is None:
            raise EnrollmentNotFoundError('Запись на курс не найдена')

        if data.total_lessons == 0:
            return 0.0

        progress = (data.completed_lessons / data.total_lessons) * 100
        return round(progress, 0)
