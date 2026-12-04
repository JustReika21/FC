from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson, LessonContent


# Course repository stub returns 3 as default for functions as
# get_lessons or for contents in get_full_lesson.
# It helps test validators and service logic
DEFAULT_MULTIPLE_VALUE = 3


class LessonRepositoryStub:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_lesson(self, lesson: Lesson) -> Lesson:
        lesson.id = 1
        return lesson

    async def get_max_lesson_position(self, course_id: int) -> int:
        return 0

    async def get_course_id(self, lesson_id: int) -> int | None:
        return 1 if lesson_id == 1 else None

    async def get_lesson_data(self, lesson_id: int) -> Lesson | None:
        if lesson_id == 1:
            return Lesson(id=1, course_id=1, title='test', position=1)
        return None

    async def get_full_lesson(self, lesson_id: int, course_id: int) -> Lesson | None:
        if lesson_id == 1 and course_id == 1:
            contents = [
                LessonContent(id=i, lesson_id=1, content=f'test {i}', type='TEXT', position=i)
                for i in range(1, DEFAULT_MULTIPLE_VALUE + 1)
            ]
            lesson = Lesson(
                id=1,
                course_id=1,
                title=f'test {1}',
                position=1,
                contents=contents
            )
            return lesson
        return None

    async def get_lesson_position(self, lesson_id: int) -> int | None:
        if 0 < lesson_id <= 3:
            return lesson_id
        return None

    async def get_total_completed_lessons(
            self,
            course_id: int,
            user_id: int
    ) -> int:
        return 0

    async def delete_lesson(self, lesson_id: int, course_id: int) -> int | None:
        if lesson_id == 1 and course_id == 1:
            return 1
        return None
