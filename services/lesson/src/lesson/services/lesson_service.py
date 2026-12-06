from sqlalchemy.exc import IntegrityError

from lesson.database.models import Lesson, UserLessonComplete
from lesson.exc.exceptions import LessonCreationError, LessonNotFound, \
    LessonCompletionError
from lesson.rabbitmq.producer import LessonProducer
from lesson.repositories.lesson_repository import LessonRepository
from lesson.services.lesson_access_service import LessonAccessService
from lesson.schemas.schemas import LessonCreateRequest, LessonCreateResponse, \
    LessonFullView, CurrentUser, LessonUpdateRequest, LessonUpdateResponse


class LessonService:
    def __init__(
            self,
            repo: LessonRepository,
            producer: LessonProducer,
            access_service: LessonAccessService,
    ): 
        self.repo = repo
        self.db = self.repo.db

        self.producer = producer
        self.access_service = access_service

    async def create_lesson(
            self,
            course_id: int,
            data: LessonCreateRequest,
            user: CurrentUser
    ) -> LessonCreateResponse:
        await self.access_service.is_course_owner_by_course_id(course_id, user)
        max_position = await self.repo.get_max_lesson_position(course_id)

        next_position = max_position + 1 if data.position > max_position else data.position

        raw_lesson = Lesson(
            course_id=course_id,
            title=data.title,
            position=next_position,
        )
        lesson = self.repo.create_lesson(raw_lesson)
        saved_lesson = await self._save_lesson(lesson)

        validated_lesson = LessonCreateResponse.model_validate(saved_lesson)

        await self.producer.publish(
            'lesson.created',
            message={'course_id': course_id},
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

    async def get_full_lesson(
            self,
            lesson_id: int,
            course_id: int,
            user: CurrentUser
    ) -> LessonFullView:
        lesson = await self.repo.get_full_lesson(lesson_id, course_id)
        if not lesson:
            raise LessonNotFound('Урок не найден')

        await self.access_service.ensure_can_access_lesson(lesson_id, course_id, user)

        completed = await self.repo.is_user_completed_lesson(lesson_id, course_id, user.id)

        validated_lesson = LessonFullView(
            id=lesson.id,
            title=lesson.title,
            position=lesson.position,
            completed=completed,
            contents=lesson.contents,
        )
        return validated_lesson

    async def update_lesson(
            self,
            lesson_id: int,
            course_id: int,
            data: LessonUpdateRequest,
            user: CurrentUser
    ) -> LessonUpdateResponse:
        await self.access_service.ensure_can_manage_lesson(lesson_id, course_id, user)
        updated_lesson = await self.repo.update_lesson(lesson_id, course_id, data)
        if updated_lesson is None:
            raise LessonNotFound('Урок не найден')
        saved_lesson = await self._save_lesson(updated_lesson)
        validated_lesson = LessonUpdateResponse.model_validate(saved_lesson)
        return validated_lesson

    async def delete_lesson(
            self,
            lesson_id: int,
            course_id: int,
            user: CurrentUser
    ) -> None:
        await self.access_service.ensure_can_manage_lesson(lesson_id, course_id, user)

        deleted_lesson_id = await self.repo.delete_lesson(lesson_id, course_id)

        if deleted_lesson_id is None:
            raise LessonNotFound('Урок не найден')

        await self.producer.publish(
            'lesson.deleted',
            message={'lesson_id': lesson_id, 'course_id': course_id},
        )

        await self.db.commit()

    async def user_lesson_complete(
            self,
            lesson_id: int,
            course_id: int,
            user: CurrentUser
    ) -> None:
        await self.access_service.ensure_can_complete_lesson(lesson_id, course_id, user)

        completed_lesson = UserLessonComplete(
            lesson_id=lesson_id,
            course_id=course_id,
            user_id=user.id,
        )
        completion = self.repo.user_lesson_complete(completed_lesson)
        await self._save_user_completed_lesson(completion)

        await self.producer.publish(
            'lesson.completed',
            message={'user_id': user.id, 'course_id': course_id},
        )

    async def _save_user_completed_lesson(self, completion: UserLessonComplete):
        try:
            await self.db.commit()
            await self.db.refresh(completion)
            return completion
        except IntegrityError:
            await self.db.rollback()
            raise LessonCompletionError('Ошибка при завершении урока')
