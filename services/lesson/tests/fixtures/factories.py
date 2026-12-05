import json
from types import SimpleNamespace
from typing import List

from collections.abc import AsyncIterator, Callable
from unittest.mock import AsyncMock

from httpx import AsyncClient, ASGITransport

from lesson.dependencies import (
    get_session,
    get_current_user,
    get_course_client,
    get_lesson_producer,
)
from lesson.main import app

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson, LessonContent, ContentType
from stubs.course_client_stub import CourseClientStub

from lesson.schemas.schemas import CurrentUser


@pytest_asyncio.fixture
async def _client_factory(
    test_get_session: AsyncSession,
    test_get_course_client_stub: CourseClientStub,
    producer_mock: AsyncMock,
) -> AsyncIterator[Callable]:
    async def create_client(user: CurrentUser) -> AsyncIterator[AsyncClient]:
        transport = ASGITransport(app=app)

        app.dependency_overrides[get_session] = lambda: test_get_session
        app.dependency_overrides[get_current_user] = lambda: user
        app.dependency_overrides[get_course_client] = (
            lambda: test_get_course_client_stub
        )
        app.dependency_overrides[get_lesson_producer] = lambda: producer_mock

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            yield client

        app.dependency_overrides.clear()

    yield create_client


@pytest_asyncio.fixture
async def create_lesson(test_get_session: AsyncSession):
    lesson = Lesson(
        title=f'test',
        course_id=1,
        position=1,
    )

    test_get_session.add(lesson)
    await test_get_session.commit()
    await test_get_session.refresh(lesson)

    return lesson


@pytest_asyncio.fixture
async def create_lessons(test_get_session: AsyncSession):
    async def _create_lessons(
            count: int,
            course_id: int = 1,
    ) -> List[Lesson]:
        lessons = [
            Lesson(
                title=f'lesson {i}',
                course_id=course_id,
                position=i + 1,
            )
            for i in range(count)
        ]
        test_get_session.add_all(lessons)

        await test_get_session.commit()
        for lesson in lessons:
            await test_get_session.refresh(lesson)

        return lessons

    return _create_lessons


@pytest_asyncio.fixture
async def create_lesson_content(test_get_session: AsyncSession):
    async def _create_lesson_content(
            lesson: Lesson,
            position: int = 1,
            content_type: ContentType = ContentType.TEXT,
    ) -> LessonContent:
        content = LessonContent(
            lesson_id=lesson.id,
            content='test',
            type=content_type,
            position=position,
        )

        test_get_session.add(content)
        await test_get_session.commit()
        await test_get_session.refresh(content)

        return content

    return _create_lesson_content


@pytest_asyncio.fixture
def make_message():
    def _make_message(routing_key: str, data: dict):
        return SimpleNamespace(
            routing_key=routing_key,
            body=json.dumps(data).encode(),
        )

    return _make_message
