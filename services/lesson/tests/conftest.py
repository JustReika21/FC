from typing import List
from unittest.mock import Mock, AsyncMock

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, \
    async_sessionmaker, create_async_engine

from lesson.database.models import Base, Lesson, LessonContent, ContentType
from lesson.dependencies import get_session
from lesson.main import app
from lesson.services.lesson_service import LessonService
from lesson.settings import settings
from stubs.lesson_repository_stub import LessonRepositoryStub


@pytest_asyncio.fixture
async def client(test_get_session: AsyncSession):
    transport = ASGITransport(app=app)
    async def _override_get_session():
        yield test_get_session

    app.dependency_overrides[get_session] = _override_get_session

    async with AsyncClient(transport=transport, base_url='http://test') as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_engine():
    engine = create_async_engine(settings.LESSON_DB_ADMIN_URL)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def test_get_session(test_engine: AsyncEngine) -> AsyncSession:
    async with test_engine.connect() as conn:
        async with conn.begin() as transaction:
            SessionMaker = async_sessionmaker(bind=conn, expire_on_commit=False)
            session = SessionMaker()
            yield session
            await session.close()
            await transaction.rollback()


@pytest.fixture
def db_mock():
    db = Mock(spec=AsyncSession)

    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()

    return db


@pytest_asyncio.fixture
async def lesson_service_with_repository_stub(db_mock) -> LessonService:
    repository = LessonRepositoryStub(db_mock)
    return LessonService(repository)


@pytest_asyncio.fixture
async def create_lessons(test_get_session: AsyncSession):
    async def _create_lessons(count: int) -> List[Lesson]:
        lessons = [
            Lesson(
                title=f'lesson {i}',
                course_id=1,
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
async def create_lesson_content(test_get_session: AsyncSession):
    async def _create_lesson_content(
            lesson: Lesson,
            position: int = 1,
            content_type: ContentType = ContentType.TEXT,
    ):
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
