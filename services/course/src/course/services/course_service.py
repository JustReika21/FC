from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from course.database.models import Course
from course.exc.exceptions import CourseCreationError, CourseNotFoundError, \
    PermissionDenied
from course.rabbitmq.producer import CourseProducer
from course.repositories.course_repository import CourseRepository, COURSE_PER_PAGE
from course.schemas.cover import CourseCoverUpload
from course.schemas.schemas import CourseCreateRequest, CourseCreateResponse, \
    CourseRead, PaginatedCoursePreview, CoursePreview, CurrentUser, \
    CourseUpdateRequest
from course.services.course_cover_storage import delete_course_cover, read_course_cover, save_course_cover
from course.settings import DEFAULT_COURSE_COVER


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
        await self._save_course(course, data.cover)
        return CourseCreateResponse.model_validate(course)

    async def _save_course(self, course: Course, cover: CourseCoverUpload | None) -> None:
        new_filename = None
        try:
            if cover is not None:
                new_filename = await run_in_threadpool(save_course_cover, cover.data, cover.extension)
                self.repo.update_course(course, {'cover_filename': new_filename})
            await self.db.commit()
        except IntegrityError:
            await self._rollback_course_save(new_filename)
            raise CourseCreationError('Ошибка создания курса')

    async def _rollback_course_save(self, new_filename: str | None) -> None:
        try:
            await self.db.rollback()
        finally:
            if new_filename is not None:
                await run_in_threadpool(delete_course_cover, new_filename)

    async def is_course_exist(self, course_id: int) -> bool:
        exist = await self.repo.is_course_exist(course_id)
        return exist

    async def is_owner(self, course_id: int, user_id: int) -> bool:
        owner = await self.repo.get_author_id(course_id)
        return owner == user_id

    async def get_courses(self, page: int) -> PaginatedCoursePreview:
        total_courses = await self.repo.get_total_courses()
        courses = await self.repo.get_courses(page)

        previews = await run_in_threadpool(lambda: [
            CoursePreview(
                id=course.id,
                title=course.title,
                description=course.description,
                cover=read_course_cover(course.cover_filename),
            )
            for course in courses
        ])

        validated_courses = PaginatedCoursePreview(
            courses=previews,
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

    async def update_course(
            self,
            course_id: int,
            data: CourseUpdateRequest,
            user: CurrentUser
    ) -> CourseRead:
        course = await self.repo.lock_for_update(course_id)

        if not course:
            raise CourseNotFoundError('Курс не найден')

        is_owner = course.author_id == user.id
        if user.role != 'admin' and not is_owner:
            await self.db.rollback()
            raise PermissionDenied('У вас нет прав изменять этот курс')

        previous_filename = course.cover_filename
        values = data.model_dump(exclude_unset=True, exclude={'cover'})
        if 'cover' in data.model_fields_set and data.cover is None:
            values['cover_filename'] = DEFAULT_COURSE_COVER
        self.repo.update_course(course, values)
        await self._save_course(course, data.cover)
        if previous_filename != course.cover_filename:
            await run_in_threadpool(delete_course_cover, previous_filename)

        validated_course = CourseRead.model_validate(course)
        return validated_course

    async def delete_course(self, course_id: int, user: CurrentUser) -> None:
        deleted_course = await self.repo.delete_course(course_id)

        if deleted_course is None:
            raise CourseNotFoundError('Курс не найден')
        elif deleted_course.author_id != user.id and user.role != 'admin':
            await self.db.rollback()
            raise PermissionDenied('У вас недостаточно прав для удаления курса')

        await self.db.commit()

        await self.producer.publish(
            'course.deleted',
            message={'course_id': course_id},
        )

        filename = deleted_course.cover_filename
        await run_in_threadpool(delete_course_cover, filename)
