from lesson.clients.course_client import CourseClient
from lesson.exc.exceptions import LessonNotFound, PermissionDenied
from lesson.repositories.lesson_access_repository import LessonAccessRepository
from lesson.schemas.schemas import CurrentUser


class LessonAccessService:
    def __init__(self, repo: LessonAccessRepository, course_client: CourseClient):
        self.repo = repo
        self.course_client = course_client

    async def is_course_owner(self, lesson_id: int, user: CurrentUser) -> None:
        course_id = await self.repo.get_course_id(lesson_id)
        if course_id is None:
            raise LessonNotFound('Урок не найден')
        await self.course_client.raise_if_not_course_owner(course_id, user)

    async def ensure_can_access_lesson(
        self,
        lesson_id: int,
        user: CurrentUser,
    ) -> None:
        lesson = await self.repo.get_lesson_data(lesson_id)
        if lesson is None:
            raise LessonNotFound('Урок не найден')

        enrolled = await self.course_client.is_user_enrolled(lesson.course_id, user.id)
        if not enrolled:
            raise PermissionDenied('Вы не записаны на курс')

        total_completed = await self.repo.get_total_completed_lessons(
            lesson.course_id,
            user.id,
        )
        if lesson.position > total_completed + 1:
            raise PermissionDenied('Для начала завершите предыдущий урок')
