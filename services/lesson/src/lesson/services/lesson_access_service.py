from lesson.clients.course_client import CourseClient
from lesson.exc.exceptions import LessonNotFound, PermissionDenied, \
    LessonContentNotFound
from lesson.repositories.lesson_access_repository import LessonAccessRepository
from lesson.schemas.schemas import CurrentUser


class LessonAccessService:
    def __init__(self, repo: LessonAccessRepository, course_client: CourseClient):
        self.repo = repo
        self.course_client = course_client

    async def is_course_owner_by_course_id(self, course_id: int, user: CurrentUser):
        await self.course_client.raise_if_not_course_owner(course_id, user)

    async def ensure_can_access_lesson(
        self,
        lesson_id: int,
        course_id: int,
        user_id: int,
    ) -> None:
        lesson = await self.repo.get_lesson_data(lesson_id)
        if lesson is None or lesson.course_id != course_id:
            raise LessonNotFound('Урок не найден')

        enrolled = await self.course_client.is_user_enrolled(lesson.course_id, user_id)
        if not enrolled:
            raise PermissionDenied('Вы не записаны на курс')

        total_completed = await self.repo.get_total_completed_lessons(
            lesson.course_id,
            user_id,
        )
        if lesson.position > total_completed + 1:
            raise PermissionDenied('Для начала завершите предыдущий урок')

    async def ensure_can_access_to_lesson_content(
        self,
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        user_id: int,
    ) -> None:
        await self.ensure_can_access_lesson(lesson_id, course_id, user_id)
        await self.ensure_content_in_lesson(lesson_id, lesson_content_id)

    async def ensure_content_in_lesson(self, lesson_id: int, lesson_content_id: int) -> None:
        exists = await self.repo.is_lesson_content_exist(lesson_content_id, lesson_id)
        if not exists:
            raise LessonContentNotFound('Такой задачи не существует')
