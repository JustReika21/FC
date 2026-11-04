from typing import List

from sqlalchemy.exc import IntegrityError

from lesson.clients.course_client import CourseClient
from lesson.database.models import Lesson
from lesson.exc.exceptions import LessonCreationError, LessonNotFound, PermissionDenied
from lesson.rabbitmq.producer import LessonProducer
from lesson.repositories.lesson_repository import LessonRepository
from lesson.schemas.schemas import LessonCreateRequest, LessonCreateResponse, \
    LessonPreview, LessonFullView, CurrentUser


class LessonService:
    def __init__(
            self,
            repo: LessonRepository,
            course_client: CourseClient,
            producer: LessonProducer,
    ):
        self.repo = repo
        self.db = self.repo.db

        self.course_client = course_client

        self.producer = producer

    async def create_lesson(
            self,
            data: LessonCreateRequest,
            user: CurrentUser
    ) -> LessonCreateResponse:
        await self.course_client.raise_if_has_no_access_to_course(data.course_id, user)

        raw_lesson = Lesson(
            course_id=data.course_id,
            title=data.title,
            position=data.position,
        )
        lesson = self.repo.create_lesson(raw_lesson)
        saved_lesson = await self._save_lesson(lesson)

        validated_lesson = LessonCreateResponse.model_validate(saved_lesson)

        await self.producer.publish(
            'lesson.created',
            message={'course_id': data.course_id},
        )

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

    async def get_full_lesson(self, lesson_id: int) -> LessonFullView:
        lesson = await self.repo.get_full_lesson(lesson_id)
        if not lesson:
            raise LessonNotFound('Урок не найден')

        validated_lesson = LessonFullView.model_validate(lesson)
        return validated_lesson

    async def delete_lesson(
            self,
            lesson_id: int,
            course_id: int,
            user: CurrentUser
    ) -> None:
        await self.course_client.raise_if_has_no_access_to_course(course_id, user)

        deleted_lesson_id = await self.repo.delete_lesson(lesson_id, course_id)

        if deleted_lesson_id is None:
            raise LessonNotFound('Урок не найден')

        await self.producer.publish(
            'lesson.deleted',
            message={'course_id': course_id},
        )

        await self.db.commit()
