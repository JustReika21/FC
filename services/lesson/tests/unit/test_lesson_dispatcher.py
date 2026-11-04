import pytest

from lesson.rabbitmq.lesson_dsipatcher import LessonDispatcher


class TestLessonDispatcher:
    @pytest.mark.asyncio
    async def test_dispatch_course_deleted(
            self, dispatcher_with_mock: LessonDispatcher, event_service, make_message
    ):
        message = make_message(
            'course.deleted',
            {'course_id': 1},
        )
    
        await dispatcher_with_mock.dispatch(message)
    
        event_service.delete_lessons_by_course_id.assert_awaited_once_with(1)
