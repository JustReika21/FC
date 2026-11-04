import pytest

from course.exc.exceptions import CourseNotFoundError
from course.repositories.course_repository import COURSE_PER_PAGE
from course.schemas.schemas import CourseCreateRequest
from stubs.course_repository_stub import TOTAL_COURSES


class TestCourseService:
    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    @pytest.mark.asyncio
    async def test_create_course(self, course_service_with_repository_stub, test_default_user):
        data = CourseCreateRequest(title='test', description='test')
        course = await course_service_with_repository_stub.create_course(data, test_default_user)

        assert course.id == 1

    @pytest.mark.asyncio
    @pytest.mark.parametrize('total', [
        0, 1, 5, 10
    ])
    async def test_update_total_lessons_valid(
            self, course_service_with_repository_stub, total
    ):
        result = await course_service_with_repository_stub.update_total_lessons(1, total)
        assert result == total

    @pytest.mark.asyncio
    async def test_get_course_exist(self, course_service_with_repository_stub):
        course = await course_service_with_repository_stub.get_course(self.EXIST_COURSE_ID)

        assert course.id == self.EXIST_COURSE_ID

    @pytest.mark.asyncio
    async def test_get_course_not_exist(self, course_service_with_repository_stub):
        with pytest.raises(CourseNotFoundError):
            await course_service_with_repository_stub.get_course(self.NOT_EXISTING_COURSE_ID)

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ('page', 'expected'), [
            (1, COURSE_PER_PAGE),
            ((TOTAL_COURSES - COURSE_PER_PAGE - 1) // COURSE_PER_PAGE, COURSE_PER_PAGE),
            (TOTAL_COURSES, 0),
        ]
    )
    async def test_get_courses(
            self, course_service_with_repository_stub, page, expected
    ):
        courses = await course_service_with_repository_stub.get_courses(page)

        assert len(courses.courses) == expected

    @pytest.mark.asyncio
    async def test_delete_course_not_found(
            self, course_service_with_repository_stub, test_default_user
    ):
        with pytest.raises(CourseNotFoundError):
            await course_service_with_repository_stub.delete_course(self.NOT_EXISTING_COURSE_ID, test_default_user)
