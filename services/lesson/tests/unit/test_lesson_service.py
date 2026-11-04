import pytest

from lesson.database.models import LessonContent
from lesson.exc.exceptions import LessonNotFound, PermissionDenied
from lesson.schemas.schemas import LessonCreateRequest

from stubs.lesson_repository_stub import DEFAULT_MULTIPLE_VALUE


class TestLessonService:
    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    EXIST_LESSON_ID = 1
    NOT_EXISTING_LESSON_ID = 999

    @pytest.mark.asyncio
    async def test_create_lesson_valid(
            self, lesson_service, test_default_user
    ):
        data = LessonCreateRequest(
            course_id=1,
            title='test',
            position=1
        )
        lesson = await lesson_service.create_lesson(data, test_default_user)

        assert lesson.id == 1

    @pytest.mark.asyncio
    async def test_create_lesson_by_admin(
            self, lesson_service, test_admin_user
    ):
        data = LessonCreateRequest(
            course_id=1,
            title='test',
            position=1
        )
        lesson = await lesson_service.create_lesson(data, test_admin_user)

        assert lesson.id == 1

    @pytest.mark.asyncio
    async def test_create_lesson_has_no_access_to_course(
            self, lesson_service, test_second_user
    ):
        data = LessonCreateRequest(
            course_id=1,
            title='test',
            position=1
        )
        with pytest.raises(PermissionDenied):
            await lesson_service.create_lesson(data, test_second_user)

    @pytest.mark.asyncio
    async def test_get_lessons_in_existing_course(self, lesson_service):
        lessons = await lesson_service.get_lessons(self.EXIST_COURSE_ID)
        assert len(lessons) == DEFAULT_MULTIPLE_VALUE

    @pytest.mark.asyncio
    async def test_get_lessons_in_not_existed_course(self, lesson_service):
        lessons = await lesson_service.get_lessons(self.NOT_EXISTING_COURSE_ID)
        assert len(lessons) == 0

    @pytest.mark.asyncio
    async def test_get_full_lesson_valid(self, lesson_service):
        lesson = await lesson_service.get_full_lesson(self.EXIST_LESSON_ID)

        assert lesson.id == 1
        assert len(lesson.contents) == DEFAULT_MULTIPLE_VALUE

    @pytest.mark.asyncio
    async def test_get_full_lesson_not_exist(self, lesson_service):
        with pytest.raises(LessonNotFound):
            await lesson_service.get_full_lesson(self.NOT_EXISTING_LESSON_ID)

    @pytest.mark.asyncio
    async def test_delete_lesson_valid(self, lesson_service, test_default_user):
        await lesson_service.delete_lesson(
            self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, test_default_user
        )

    @pytest.mark.asyncio
    async def test_delete_lesson_by_admin(self, lesson_service, test_admin_user):
        await lesson_service.delete_lesson(
            self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, test_admin_user
        )

    @pytest.mark.asyncio
    async def test_delete_lesson_has_no_access_to_course(self, lesson_service, test_second_user):
        with pytest.raises(PermissionDenied):
            await lesson_service.delete_lesson(
                self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, test_second_user
            )

    @pytest.mark.asyncio
    async def test_delete_lesson_in_not_existing_course(self, lesson_service, test_default_user):
        with pytest.raises(PermissionDenied):
            await lesson_service.delete_lesson(
                self.EXIST_LESSON_ID, self.NOT_EXISTING_COURSE_ID, test_default_user
            )

    @pytest.mark.asyncio
    async def test_delete_not_existing_lesson(self, lesson_service, test_default_user):
        with pytest.raises(LessonNotFound):
            await lesson_service.delete_lesson(
                self.NOT_EXISTING_LESSON_ID, self.EXIST_LESSON_ID, test_default_user
            )
