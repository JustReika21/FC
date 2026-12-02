from sqlalchemy import select, func, Sequence, delete
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.models import Course

COURSE_PER_PAGE = 8


class CourseRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def lock_for_update(self, course_id: int) -> Course | None:
        stmt = select(Course).where(Course.id == course_id).with_for_update()
        return await self.db.scalar(stmt)

    def create_course(self, course: Course) -> Course:
        self.db.add(course)
        return course

    async def get_course(self, course_id: int) -> Course | None:
        stmt = select(Course).where(Course.id == course_id)
        return await self.db.scalar(stmt)

    async def get_total_courses(self) -> int:
        stmt = select(func.count(Course.id))
        return await self.db.scalar(stmt)

    async def is_course_exist(self, course_id: int) -> bool:
        stmt = select(
            select(Course.id)
            .where(Course.id == course_id)
            .exists()
        )
        return await self.db.scalar(stmt)

    async def get_author_id(self, course_id: int) -> bool | None:
        stmt = select(Course.author_id).where(Course.id == course_id)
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

    def update_course(self, course: Course, values: dict) -> None:
        for field, value in values.items():
            setattr(course, field, value)

    async def delete_course(self, course_id: int) -> Course | None:
        stmt = (
            delete(Course)
            .where(Course.id == course_id)
            .returning(Course)
        )
        return await self.db.scalar(stmt)
