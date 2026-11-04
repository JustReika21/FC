from sqlalchemy import Sequence
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.models import Course
from course.repositories.course_repository import COURSE_PER_PAGE
from course.schemas.schemas import CourseCreateRequest


TOTAL_COURSES = 100
DEFAULT_MULTIPLE_VALUE = 3


class CourseRepositoryStub:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_course(self, course: Course) -> Course:
        course.id = 1
        return course

    async def update_total_lessons(self, course_id: int, total: int) -> int:
        if course_id == 1:
            return total
        return -1

    async def get_course(self, course_id: int) -> Course | None:
        if course_id == 1:
            return Course(id=1, author_id=1, title='test', description='test', total_lessons=0)
        return None

    async def get_total_courses(self) -> int:
        return TOTAL_COURSES
    
    async def get_courses(self, page: int) -> Sequence[Course]:
        start = (page - 1) * COURSE_PER_PAGE
        end = min(start + COURSE_PER_PAGE, TOTAL_COURSES)
        return [
            Course(id=i, author_id=1, title='test', description='test', total_lessons=0)
            for i in range(start, end)
        ]

    async def delete_course(self, course_id: int) -> int | None:
        if course_id == 1:
            return 1
        return None
