from typing import List

from sqlalchemy.exc import IntegrityError

from lesson.clients.course_client import CourseClient
from lesson.database.models import Lesson, LessonContent
from lesson.exc.exceptions import LessonCreationError, LessonNotFound, \
    LessonContentCreationError
from lesson.repositories.repository import LessonRepository
from lesson.schemas.schemas import LessonCreateRequest, LessonCreateResponse, \
    LessonPreview, LessonContentCreateResponse, LessonContentCreateRequest, \
    LessonFullView


class LessonService:
    def __init__(self, repo: LessonRepository):
        self.repo = repo
        self.db = self.repo.db

        # self.course_client = course_client

    async def create_lesson(self, data: LessonCreateRequest) -> LessonCreateResponse:
        raw_lesson = Lesson(
            course_id=data.course_id,
            title=data.title,
            position=data.position,
        )
        lesson = self.repo.create_lesson(raw_lesson)
        saved_lesson = await self._save_lesson(lesson)

        validated_lesson = LessonCreateResponse.model_validate(saved_lesson)
        return validated_lesson

    async def _save_lesson(self, lesson: Lesson):
        try:
            await self.db.commit()
            await self.db.refresh(lesson)
            return lesson
        except IntegrityError:
            await self.db.rollback()
            raise LessonCreationError('Ошибка при создании урока')

    async def get_lessons(self, course_id: int) -> List[LessonPreview]:
        lessons = await self.repo.get_lessons(course_id)
        validated_lessons = [
            LessonPreview.model_validate(lesson)
            for lesson in lessons
        ]
        return validated_lessons

    async def create_lesson_content(
            self,
            lesson_id: int,
            data: LessonContentCreateRequest
    ) -> LessonContentCreateResponse:
        await self.raise_if_lesson_is_not_exist(lesson_id)

        raw_content = LessonContent(
            lesson_id=lesson_id,
            content=data.content,
            type=data.type,
            position=data.position,
        )
        content = self.repo.create_lesson_content(raw_content)
        saved_content = await self._save_lesson_content(content)

        validated_content = LessonContentCreateResponse.model_validate(saved_content)
        return validated_content

    async def raise_if_lesson_is_not_exist(self, lesson_id: int) -> None:
        exist = await self.repo.is_lesson_exist(lesson_id)
        if not exist:
            raise LessonNotFound('Урок не найден')

    async def _save_lesson_content(self, content: LessonContent):
        try:
            await self.db.commit()
            await self.db.refresh(content)
            return content
        except IntegrityError:
            await self.db.rollback()
            raise LessonContentCreationError('Ошибка при создании урока')

    async def get_full_lesson(self, lesson_id: int) -> LessonFullView:
        await self.raise_if_lesson_is_not_exist(lesson_id)
        lesson = await self.repo.get_full_lesson(lesson_id)

        validated_lesson = LessonFullView.model_validate(lesson)
        return validated_lesson
