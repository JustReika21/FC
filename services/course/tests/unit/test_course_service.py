from unittest.mock import AsyncMock

import pytest
from sqlalchemy.exc import IntegrityError

from course.database.models import Course
from course.exc.exceptions import CourseCreationError, CourseNotFoundError
from course.repositories.course_repository import COURSE_PER_PAGE
from course.schemas.cover import CourseCoverUpload
from course.schemas.schemas import CourseCreateRequest, CourseUpdateRequest
from course.services.course_cover_storage import DEFAULT_COURSE_COVER_PATH
from course.settings import settings
from stubs.course_repository_stub import TOTAL_COURSES


class TestCourseService:
    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    @pytest.mark.asyncio
    async def test_create_course(self, course_service, test_default_user):
        data = CourseCreateRequest(title='test', description='test')
        course = await course_service.create_course(data, test_default_user)

        assert course.id == 1

    @pytest.mark.asyncio
    async def test_get_course_exist(self, course_service):
        course = await course_service.get_course(self.EXIST_COURSE_ID)

        assert course.id == self.EXIST_COURSE_ID

    @pytest.mark.asyncio
    async def test_get_course_not_exist(self, course_service):
        with pytest.raises(CourseNotFoundError):
            await course_service.get_course(self.NOT_EXISTING_COURSE_ID)

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ('page', 'expected'), [
            (1, COURSE_PER_PAGE),
            ((TOTAL_COURSES - COURSE_PER_PAGE - 1) // COURSE_PER_PAGE, COURSE_PER_PAGE),
            (TOTAL_COURSES, 0),
        ]
    )
    async def test_get_courses(
            self, course_service, page, expected
    ):
        courses = await course_service.get_courses(page)

        assert len(courses.courses) == expected

    @pytest.mark.asyncio
    async def test_delete_course_not_found(
            self, course_service, test_default_user
    ):
        with pytest.raises(CourseNotFoundError):
            await course_service.delete_course(self.NOT_EXISTING_COURSE_ID, test_default_user)

    @pytest.mark.asyncio
    async def test_update_failure_preserves_previous_cover(
            self, course_service, db_mock, test_default_user, tmp_path, monkeypatch,
    ):
        monkeypatch.setattr(settings, 'COURSE_COVER_DIR', tmp_path)
        original = tmp_path / 'old.jpg'
        original.write_bytes(DEFAULT_COURSE_COVER_PATH.read_bytes())
        course = Course(id=1, author_id=test_default_user.id, cover_filename=original.name)
        course_service.repo.get_course = AsyncMock(return_value=course)
        data = CourseUpdateRequest(cover=CourseCoverUpload(data=original.read_bytes()))
        db_mock.flush.side_effect = IntegrityError(None, None, Exception())

        with pytest.raises(CourseCreationError):
            await course_service.update_course(course.id, data, test_default_user)

        db_mock.rollback.assert_awaited_once()
        db_mock.commit.assert_not_awaited()
        assert list(tmp_path.iterdir()) == [original]
