
from sqlalchemy import select, func, Sequence, delete
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.models import Course


COURSE_PER_PAGE = 10


class CourseRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_course(self, course: Course) -> Course:
        self.db.add(course)
        return course

    async def get_course(self, course_id: int) -> Course | None:
        stmt = select(Course).where(Course.id == course_id)
        result = await self.db.scalar(stmt)
        return result

    async def get_total_courses(self) -> int:
        stmt = select(func.count(Course.id))
        result = await self.db.scalar(stmt)
        return result

    async def is_course_exist(self, course_id: int) -> bool:
        stmt = select(
            select(Course.id)
            .where(Course.id == course_id)
            .exists()
        )
        return await self.db.scalar(stmt)

    async def get_courses(self, page: int) -> Sequence[Course]:
        stmt = (
            select(Course)
            .offset((page - 1) * COURSE_PER_PAGE)
            .limit(COURSE_PER_PAGE)
            .order_by(Course.id)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def delete_course(self, course_id: int) -> int | None:
        stmt = (
            delete(Course)
            .where(Course.id == course_id)
            .returning(Course.id)
        )
        result = await self.db.scalar(stmt)
        return result
