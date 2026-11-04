from sqlalchemy.exc import IntegrityError

from lesson.clients.course_client import CourseClient
from lesson.database.models import Lesson, UserLessonComplete
from lesson.exc.exceptions import LessonCreationError, LessonNotFound, \
    PermissionDenied, LessonCompletionError
from lesson.rabbitmq.producer import LessonProducer
from lesson.repositories.lesson_repository import LessonRepository
from lesson.schemas.schemas import LessonCreateRequest, LessonCreateResponse, \
    LessonFullView, CurrentUser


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

    async def get_full_lesson(
            self,
            lesson_id: int,
            course_id: int,
            user: CurrentUser
    ) -> LessonFullView:
        lesson = await self.repo.get_full_lesson(lesson_id, course_id)
        if not lesson:
            raise LessonNotFound('Урок не найден')

        await self.has_access_to_lesson(lesson.id, course_id, user)

        validated_lesson = LessonFullView.model_validate(lesson)
        return validated_lesson

    async def has_access_to_lesson(
            self,
            lesson_id: int,
            course_id: int,
            user: CurrentUser
    ) -> None:
        enrolled = await self.course_client.is_user_enrolled(course_id, user.id)
        if not enrolled:
            raise PermissionDenied('Вы не записаны на курс')

        lesson_position = await self.repo.get_lesson_position(lesson_id)
        if not lesson_position:
            raise LessonNotFound('Урок не найден')
        
        total_completed = await self.repo.get_total_completed_lessons(course_id, user.id)
        if lesson_position > total_completed + 1:
            raise PermissionDenied('Для начала завершите предыдущий урок')
        return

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

    async def user_lesson_complete(
            self,
            lesson_id: int,
            course_id: int,
            user: CurrentUser
    ) -> None:
        await self.has_access_to_lesson(lesson_id, course_id, user)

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
