import pytest

from course.rabbitmq.course_event_service import CourseEventService


class TestEventCourseAPI:
    @pytest.mark.asyncio
    @pytest.mark.parametrize('total', [
        -1, 1, 2, 10
    ])
    async def test_update_total_lessons_valid(
            self, course_event_service: CourseEventService, total
    ):
        result = await course_event_service.update_total_lessons(1, total)
        assert result == total
