from sqlalchemy.exc import IntegrityError

from lesson.clients.course_client import CourseClient
from lesson.database.models import LessonContent
from lesson.exc.exceptions import LessonContentCreationError, \
    LessonContentNotFound
from lesson.repositories.lesson_content_repository import LessonContentRepository
from lesson.schemas.schemas import LessonContentCreateResponse, \
    LessonContentCreateRequest, CurrentUser, LessonContentUpdateRequest, \
    LessonContentUpdateResponse
from lesson.services.lesson_access_service import LessonAccessService


class LessonContentService:
    def __init__(
            self,
            repo: LessonContentRepository,
            course_client: CourseClient,
            access_service: LessonAccessService,
    ):
        self.repo = repo
        self.db = self.repo.db

        self.course_client = course_client
        self.access_service = access_service

    async def create_lesson_content(
            self,
            lesson_id: int,
            course_id: int,
            data: LessonContentCreateRequest,
            user: CurrentUser
    ) -> LessonContentCreateResponse:
        await self.access_service.ensure_can_manage_lesson(lesson_id, course_id, user)

        max_position = await self.repo.get_max_lesson_content_position(lesson_id)
        next_position = max_position + 1 if data.position > max_position else data.position

        raw_content = LessonContent(
            lesson_id=lesson_id,
            content=data.content,
            type=data.type,
            position=next_position,
            default_code=data.default_code,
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

    async def update_lesson_content(
            self,
            lesson_id: int,
            course_id: int,
            content_id: int,
            data: LessonContentUpdateRequest,
            user: CurrentUser
    ) -> LessonContentUpdateResponse:
        await self.access_service.ensure_can_manage_lesson(lesson_id, course_id, user)
        updated_lesson_content = await self.repo.update_lesson_content(content_id, lesson_id, data)
        if updated_lesson_content is None:
            raise LessonContentNotFound('Контент урока не найден')
        saved_lesson_content = await self._save_lesson_content(updated_lesson_content)
        validated_content = LessonContentUpdateResponse.model_validate(saved_lesson_content)
        return validated_content

    async def delete_lesson_content(
            self,
            lesson_id: int,
            course_id: int,
            content_id: int,
            user: CurrentUser
    ) -> None:
        await self.access_service.ensure_can_manage_lesson(lesson_id, course_id, user)

        deleted_lesson_content_id = await self.repo.delete_lesson_content(
            content_id, lesson_id
        )

        if deleted_lesson_content_id is None:
            raise LessonContentNotFound('Контент урока не найден')

        await self.db.commit()

    async def user_has_access_to_lesson_content(
            self,
            lesson_id: int,
            course_id: int,
            lesson_content_id: int,
            user: CurrentUser,
    ) -> bool:
        await self.access_service.ensure_can_access_to_lesson_content(
            lesson_id, course_id, lesson_content_id, user,
        )
        return True
