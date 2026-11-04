from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson, LessonContent


class LessonRepositoryStub:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_lesson(self, lesson: Lesson) -> Lesson:
        lesson.id = 1
        return lesson

    async def get_lessons(self, course_id: int) -> Sequence[Lesson]:
        if course_id == 1:
            return [
                Lesson(id=i, course_id=1, title=f'test {i}', position=i)
                for i in range(1, 4)
            ]
        return []

    async def is_lesson_exist(self, lesson_id: int) -> bool:
        if lesson_id == 1:
            return True
        return False

    def create_lesson_content(self, content: LessonContent) -> LessonContent:
        content.id = 1
        return content

    async def get_full_lesson(self, lesson_id: int) -> Lesson | None:
        if lesson_id == 1:
            contents = [
                LessonContent(id=i, lesson_id=1, content=f'test {i}', type='TEXT', position=i)
                for i in range(1, 4)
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
