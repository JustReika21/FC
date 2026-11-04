from sqlalchemy.exc import IntegrityError

from lesson.clients.course_client import CourseClient
from lesson.database.models import LessonContent
from lesson.exc.exceptions import LessonNotFound, LessonContentCreationError, \
    LessonContentNotFound
from lesson.repositories.lesson_content_repository import LessonContentRepository
from lesson.schemas.schemas import LessonContentCreateResponse, \
    LessonContentCreateRequest, CurrentUser


class LessonContentService:
    def __init__(
            self,
            repo: LessonContentRepository,
            course_client: CourseClient,
    ):
        self.repo = repo
        self.db = self.repo.db

        self.course_client = course_client

    async def create_lesson_content(
            self,
            lesson_id: int,
            data: LessonContentCreateRequest,
            user: CurrentUser
    ) -> LessonContentCreateResponse:
        course_id = await self.repo.get_course_id_by_lesson_id(lesson_id)
        if not course_id:
            raise LessonNotFound('Урок не найден')
        await self.course_client.raise_if_has_no_access_to_course(course_id, user)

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

    async def _save_lesson_content(self, content: LessonContent):
        try:
            await self.db.commit()
            await self.db.refresh(content)
            return content
        except IntegrityError:
            await self.db.rollback()
            raise LessonContentCreationError('Ошибка при создании урока')

    async def delete_lesson_content(
            self,
            lesson_id: int,
            content_id: int,
            user: CurrentUser
    ) -> None:
        course_id = await self.repo.get_course_id_by_lesson_id(lesson_id)
        if not course_id:
            raise LessonNotFound('Урок не найден')
        await self.course_client.raise_if_has_no_access_to_course(course_id, user)

        deleted_lesson_content_id = await self.repo.delete_lesson_content(
            content_id, lesson_id
        )

        if deleted_lesson_content_id is None:
            raise LessonContentNotFound('Контент урока не найден')

        await self.db.commit()
