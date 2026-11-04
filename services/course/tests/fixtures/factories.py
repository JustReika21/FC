import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from course.schemas.schemas import CurrentUser
from course.database.models import Course, Enrollment


@pytest_asyncio.fixture
async def create_course(test_get_session: AsyncSession):
    async def _create_course(
            title: str = 'title',
            description: str = 'test',
            author_id: int = 1,
            total_lessons: int = 1,
    ) -> Course:
        course = Course(
            title=title, description=description, author_id=author_id, total_lessons=total_lessons
        )
        test_get_session.add(course)
        await test_get_session.commit()
        await test_get_session.refresh(course)
        return course

    return _create_course


@pytest_asyncio.fixture
async def create_enrollment(test_get_session: AsyncSession):
    async def _create_enrollment(
            course: Course,
            user: CurrentUser,
            completed_lessons: int = 0
    ) -> Enrollment:
        enrollment = Enrollment(user_id=user.id, course_id=course.id, completed_lessons=completed_lessons)
        test_get_session.add(enrollment)
        await test_get_session.commit()
        await test_get_session.refresh(enrollment)
        return enrollment

    return _create_enrollment
