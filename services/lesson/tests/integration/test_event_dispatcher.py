import pytest

from lesson.rabbitmq.lesson_dsipatcher import LessonDispatcher


class TestLessonDispatcher:
    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    @pytest.mark.asyncio
    async def test_delete_lessons_by_course_id(
            self, lesson_event_dispatcher: LessonDispatcher, make_message, create_lessons
    ):
        await create_lessons(3, self.EXIST_COURSE_ID)
        message = make_message(
            'course.deleted',
            {'course_id': self.EXIST_COURSE_ID},
        )
        await lesson_event_dispatcher.dispatch(message)
    # TODO: СДЕЛАТЬ ПРОВЕРКУ УДАЛЕНИЯ КУРСОВ ИЗ БД.
