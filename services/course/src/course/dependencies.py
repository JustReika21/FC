from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from course.database.db import async_session
from course.repositories.repository import CourseRepository
from course.schemas.schemas import CurrentUser
from course.services.service import CourseService
from typing import Annotated


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def get_course_service(
        db: AsyncSession = Depends(get_session)
) -> CourseService:
    repository = CourseRepository(db)
    return CourseService(repository)


async def get_current_user(
    x_user_id: Annotated[int, Header(alias='X-User-ID')],
    x_user_role: Annotated[str, Header(alias="X-User-Role")],
) -> CurrentUser:
    return CurrentUser(
        id=x_user_id,
        role=x_user_role,
    )
