from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import LessonContent


class LessonContentRepositoryStub:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_lesson_content(self, content: LessonContent) -> LessonContent:
        content.id = 1
        return content

    async def get_course_id_by_lesson_id(self, lesson_id: int) -> int | None:
        if lesson_id == 1:
            return 1
        return None

    async def delete_lesson_content(
            self,
            content_id: int,
            lesson_id: int,
    ) -> int | None:
        if lesson_id == 1 and content_id == 1:
            return 1
        return None
