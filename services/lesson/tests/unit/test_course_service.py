import pytest

from stubs.lesson_repository_stub import DEFAULT_MULTIPLE_VALUE


class TestCourseService:
    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    @pytest.mark.asyncio
    async def test_get_lessons_in_existing_course(self, course_service):
        lessons = await course_service.get_lessons(self.EXIST_COURSE_ID)
        assert len(lessons) == DEFAULT_MULTIPLE_VALUE

    @pytest.mark.asyncio
    async def test_get_lessons_in_not_existed_course(self, course_service):
        lessons = await course_service.get_lessons(self.NOT_EXISTING_COURSE_ID)
        assert len(lessons) == 0

    @pytest.mark.asyncio
    async def test_get_total_lessons_in_existing_course(self, course_service):
        total = await course_service.get_total_lessons(self.EXIST_COURSE_ID)
        assert total == DEFAULT_MULTIPLE_VALUE

    @pytest.mark.asyncio
    async def test_get_completed_lessons_in_existing_course(self, course_service):
        total = await course_service.get_total_lessons(self.NOT_EXISTING_COURSE_ID)
        assert total == 0

    @pytest.mark.asyncio
    async def test_get_completed_lessons_count_valid(self, course_service, test_default_user):
        total_completed = await course_service.get_completed_lessons_count(
            self.EXIST_COURSE_ID, test_default_user.id
        )
        assert total_completed == DEFAULT_MULTIPLE_VALUE

    @pytest.mark.asyncio
    async def test_get_completed_lessons_count_for_not_enrolled_user(self, course_service, test_second_user):
        total_completed = await course_service.get_completed_lessons_count(
            self.EXIST_COURSE_ID, test_second_user.id
        )
        assert total_completed == 0

    @pytest.mark.asyncio
    async def test_get_completed_lessons_count_in_not_existing_course(self, course_service, test_default_user):
        total_completed = await course_service.get_completed_lessons_count(
            self.NOT_EXISTING_COURSE_ID, test_default_user.id
        )
        assert total_completed == 0
