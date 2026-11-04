from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.db import async_session
from course.repositories.repository import CourseRepository
from course.services.service import CourseService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def get_course_service(
        db: AsyncSession = Depends(get_session)
) -> CourseService:
    repository = CourseRepository(db)
    return CourseService(repository)
