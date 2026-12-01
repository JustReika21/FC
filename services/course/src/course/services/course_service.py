from sqlalchemy.exc import IntegrityError

from course.database.models import Course
from course.exc.exceptions import CourseCreationError, CourseNotFoundError, \
    PermissionDenied
from course.rabbitmq.producer import CourseProducer
from course.repositories.course_repository import CourseRepository, COURSE_PER_PAGE
from course.schemas.schemas import CourseCreateRequest, CourseCreateResponse, \
    CourseRead, PaginatedCoursePreview, CoursePreview, CurrentUser, \
    CourseUpdateRequest


class CourseService:
    def __init__(self, repo: CourseRepository, producer: CourseProducer):
        self.repo = repo
        self.db = self.repo.db

        self.producer = producer

    async def create_course(
            self,
            data: CourseCreateRequest,
            user: CurrentUser
    ) -> CourseCreateResponse:
        raw_course = Course(
            author_id=user.id,
            title=data.title,
            description=data.description,
        )
        course = self.repo.create_course(raw_course)
        saved_course = await self._save_course(course)

        validated_course = CourseCreateResponse.model_validate(saved_course)
        return validated_course

    async def _save_course(self, course: Course) -> Course:
        try:
            await self.db.commit()
            await self.db.refresh(course)
            return course

        except IntegrityError:
            await self.db.rollback()
            raise CourseCreationError('Ошибка создания курса')

    async def is_course_exist(self, course_id: int) -> bool:
        exist = await self.repo.is_course_exist(course_id)
        return exist

    async def is_owner(self, course_id: int, user_id: int) -> bool:
        owner = await self.repo.get_author_id(course_id)
        return owner == user_id

    async def get_courses(self, page: int) -> PaginatedCoursePreview:
        total_courses = await self.repo.get_total_courses()
        courses = await self.repo.get_courses(page)

        validated_courses = PaginatedCoursePreview(
            courses=[CoursePreview.model_validate(course) for course in courses],
            total=total_courses,
            page=page,
            limit=COURSE_PER_PAGE,
            pages=(total_courses + COURSE_PER_PAGE - 1) // COURSE_PER_PAGE
        )
        return validated_courses

    async def get_course(self, course_id: int) -> CourseRead:
        course = await self.repo.get_course(course_id)

        if not course:
            raise CourseNotFoundError('Курс не найден')

        validated_course = CourseRead.model_validate(course)
        return validated_course

    async def update_course(self, course_id: int, data: CourseUpdateRequest) -> CourseRead:
        updated_course = await self.repo.update_course(course_id, data)
        saved_course = await self._save_course(updated_course)
        validated_course = CourseRead.model_validate(saved_course)
        return validated_course

    async def delete_course(self, course_id: int, user: CurrentUser) -> None:
        deleted_course_author_id = await self.repo.delete_course(course_id)

        if deleted_course_author_id is None:
            raise CourseNotFoundError('Курс не найден')
        elif deleted_course_author_id != user.id and user.role != 'admin':
            await self.db.rollback()
            raise PermissionDenied('У вас недостаточно прав для удаления курса')

        await self.producer.publish(
            'course.deleted',
            message={'course_id': course_id},
        )

        await self.db.commit()
