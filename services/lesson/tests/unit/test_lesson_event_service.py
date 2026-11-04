import pytest


class TestLessonEventService:

    @pytest.mark.asyncio
    async def test_delete_lessons_by_course_id(self, lesson_event_service_with_mock):
        await lesson_event_service_with_mock.delete_lessons_by_course_id(1)

        lesson_event_service_with_mock.db.commit.assert_awaited_once()
