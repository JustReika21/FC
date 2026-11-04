from typing import Annotated

from fastapi import Depends, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.clients.course_client import CourseClient
from lesson.database.db import async_session
from lesson.repositories.repository import LessonRepository
from lesson.schemas.schemas import CurrentUser
from lesson.services.lesson_service import LessonService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


async def get_course_client(request: Request) -> CourseClient:
    client = request.app.state.http_client
    return CourseClient(client)


def get_lesson_service(
        db: AsyncSession = Depends(get_session),
        course_client: CourseClient = Depends(get_course_client)
) -> LessonService:
    repository = LessonRepository(db)
    return LessonService(repository, course_client)


async def get_current_user(
    x_user_id: Annotated[int, Header(alias='X-User-ID')],
    x_user_role: Annotated[str, Header(alias="X-User-Role")],
) -> CurrentUser:
    return CurrentUser(
        id=x_user_id,
        role=x_user_role,
    )
