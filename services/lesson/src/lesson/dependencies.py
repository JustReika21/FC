from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.clients.course_client import CourseClient
from lesson.database.db import async_session
from lesson.repositories.repository import LessonRepository
from lesson.services.service import LessonService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


async def get_course_client(request: Request) -> CourseClient:
    client = request.app.state.http_client
    return CourseClient(client)


def get_lesson_service(
        db: AsyncSession = Depends(get_session),
        # course_client: CourseClient = Depends(get_course_client)
) -> LessonService:
    repository = LessonRepository(db)
    return LessonService(repository)
