import pytest

from lesson.database.models import LessonContent
from lesson.exc.exceptions import LessonNotFound, PermissionDenied, \
    LessonContentNotFound

class TestLessonContentService:
    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    EXIST_LESSON_ID = 1
    NOT_EXISTING_LESSON_ID = 999

    EXIST_LESSON_CONTENT_ID = 1
    NOT_EXISTING_LESSON_CONTENT_ID = 999

    @pytest.mark.asyncio
    async def test_create_lesson_content_valid(
            self, lesson_content_service, test_default_user
    ):
        data = LessonContent(
            content='test',
            type='TEXT',
            position=1,
        )
        content = await lesson_content_service.create_lesson_content(
            self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, data, test_default_user
        )
        assert content.id == 1

    @pytest.mark.asyncio
    async def test_create_lesson_content_for_not_existing_lesson(
            self, lesson_content_service, test_default_user
    ):
        data = LessonContent(
            content='test',
            type='TEXT',
            position=1,
        )
        with pytest.raises(LessonNotFound):
            await lesson_content_service.create_lesson_content(
                self.NOT_EXISTING_LESSON_ID, self.EXIST_COURSE_ID, data, test_default_user
            )

    @pytest.mark.asyncio
    async def test_create_lesson_content_has_no_access(
            self, lesson_content_service, test_second_user
    ):
        data = LessonContent(
            content='test',
            type='TEXT',
            position=1,
        )
        with pytest.raises(PermissionDenied):
            await lesson_content_service.create_lesson_content(
                self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, data, test_second_user
            )

    @pytest.mark.asyncio
    async def test_create_lesson_content_by_admin(
            self, lesson_content_service, test_admin_user
    ):
        data = LessonContent(
            content='test',
            type='TEXT',
            position=1,
        )
        content = await lesson_content_service.create_lesson_content(
            self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, data, test_admin_user
        )
        assert content.id == 1

    @pytest.mark.asyncio
    async def test_delete_lesson_content_valid(self, lesson_content_service, test_default_user):
        await lesson_content_service.delete_lesson_content(
            self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, self.EXIST_LESSON_CONTENT_ID, test_default_user
        )

    @pytest.mark.asyncio
    async def test_delete_lesson_content_for_not_existing_lesson(self, lesson_content_service, test_default_user):
        with pytest.raises(LessonNotFound):
            await lesson_content_service.delete_lesson_content(
                self.NOT_EXISTING_LESSON_ID, self.EXIST_COURSE_ID, self.EXIST_LESSON_CONTENT_ID, test_default_user
            )

    @pytest.mark.asyncio
    async def test_create_lesson_content_for_not_existing_lesson_content(self, lesson_content_service, test_default_user):
        with pytest.raises(LessonContentNotFound):
            await lesson_content_service.delete_lesson_content(
                self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, self.NOT_EXISTING_LESSON_CONTENT_ID, test_default_user
            )

    @pytest.mark.asyncio
    async def test_delete_lesson_content_has_no_access(self, lesson_content_service, test_second_user):
        with pytest.raises(PermissionDenied):
            await lesson_content_service.delete_lesson_content(
                self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, self.EXIST_LESSON_CONTENT_ID, test_second_user
            )

    @pytest.mark.asyncio
    async def test_delete_lesson_content_by_admin(self, lesson_content_service, test_admin_user):
        await lesson_content_service.delete_lesson_content(
            self.EXIST_LESSON_ID, self.EXIST_COURSE_ID, self.EXIST_LESSON_CONTENT_ID, test_admin_user
        )
