from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.db import async_session
from course.repositories.course_repository import CourseRepository
from course.repositories.enrollment_repository import EnrollmentRepository
from course.schemas.schemas import CurrentUser
from course.services.course_service import CourseService
from typing import Annotated

from course.services.enrollment_service import EnrollmentService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def get_course_service(
        db: AsyncSession = Depends(get_session)
) -> CourseService:
    repository = CourseRepository(db)
    return CourseService(repository)


def get_enrollment_service(
        db: AsyncSession = Depends(get_session)
) -> EnrollmentService:
    repository = EnrollmentRepository(db)
    return EnrollmentService(repository)


async def get_current_user(
    x_user_id: Annotated[int, Header(alias='X-User-ID')],
    x_user_role: Annotated[str, Header(alias="X-User-Role")],
) -> CurrentUser:
    return CurrentUser(
        id=x_user_id,
        role=x_user_role,
    )
