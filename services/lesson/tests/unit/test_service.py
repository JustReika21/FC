import pytest

from lesson.database.models import LessonContent
from lesson.schemas.schemas import LessonCreateRequest


class TestLessonService:
    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    EXIST_LESSON_ID = 1
    NOT_EXISTING_LESSON_ID = 999

    @pytest.mark.asyncio
    async def test_create_lesson_valid(self, lesson_service_with_repository_stub):
        data = LessonCreateRequest(
            course_id=1,
            title='test',
            position=1
        )
        lesson = await lesson_service_with_repository_stub.create_lesson(data)

        assert lesson.id == 1

    @pytest.mark.asyncio
    async def test_get_lessons_in_existed_course(self, lesson_service_with_repository_stub):
        lessons = await lesson_service_with_repository_stub.get_lessons(self.EXIST_COURSE_ID)
        assert len(lessons) == 3

    @pytest.mark.asyncio
    async def test_create_lesson_content_valid(self, lesson_service_with_repository_stub):
        data = LessonContent(
            lesson_id=1,
            content='test',
            type='TEXT',
            position=1,
        )
        content = await lesson_service_with_repository_stub.create_lesson_content(1, data)
        assert content.id == 1

    @pytest.mark.asyncio
    async def test_get_full_lesson(self, lesson_service_with_repository_stub):
        lesson = await lesson_service_with_repository_stub.get_full_lesson(self.EXIST_LESSON_ID)

        assert lesson.id == 1
        assert len(lesson.contents) == 3
