from unittest.mock import Mock, AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker, AsyncEngine

from course.schemas.schemas import CurrentUser
from course.services.course_service import CourseService
from course.services.enrollment_service import EnrollmentService
from course.settings import settings
from course.main import app
from course.dependencies import get_session, get_current_user
from course.database.models import Base, Course, Enrollment

from stubs.course_repository_stub import CourseRepositoryStub
from stubs.enrollment_repository_stub import EnrollmentRepositoryStub

@pytest_asyncio.fixture
async def client(test_get_session: AsyncSession, test_default_user: CurrentUser) -> AsyncClient:
    transport = ASGITransport(app=app)
    async def _override_get_session():
        yield test_get_session

    async def _override_user():
        yield test_default_user

    app.dependency_overrides[get_session] = _override_get_session
    app.dependency_overrides[get_current_user] = _override_user


    async with AsyncClient(transport=transport, base_url='http://test') as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_client(test_get_session: AsyncSession, test_admin_user: CurrentUser) -> AsyncClient:
    transport = ASGITransport(app=app)
    async def _override_get_session():
        yield test_get_session

    async def _override_admin_user():
        yield test_admin_user

    app.dependency_overrides[get_session] = _override_get_session
    app.dependency_overrides[get_current_user] = _override_admin_user

    async with AsyncClient(transport=transport, base_url='http://test') as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_engine():
    engine = create_async_engine(settings.COURSE_DB_ADMIN_URL)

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
async def course_service_with_repository_stub(db_mock) -> CourseService:
    repository = CourseRepositoryStub(db_mock)
    return CourseService(repository)


@pytest_asyncio.fixture
async def enrollment_service_with_repository_stub(db_mock) -> EnrollmentService:
    repository = EnrollmentRepositoryStub(db_mock)
    return EnrollmentService(repository)


@pytest_asyncio.fixture
async def create_course(test_get_session: AsyncSession):
    async def _create_course(
            title: str = 'title',
            description: str = 'test',
            author_id: int = 1,
    ) -> Course:
        course = Course(title=title, description=description, author_id=author_id)
        test_get_session.add(course)
        await test_get_session.commit()
        await test_get_session.refresh(course)
        return course

    return _create_course


@pytest.fixture
def test_default_user() -> CurrentUser:
    return CurrentUser(
        id=1,
        role='user',
    )


@pytest.fixture
def test_admin_user() -> CurrentUser:
    return CurrentUser(
        id=2,
        role='admin',
    )


@pytest_asyncio.fixture
async def create_enrollment(test_get_session: AsyncSession):
    async def _create_enrollment(
            course: Course,
            user: CurrentUser,
            progress: int = 0
    ) -> Enrollment:
        enrollment = Enrollment(user_id=user.id, course_id=course.id, progress=progress)
        test_get_session.add(enrollment)
        await test_get_session.commit()
        await test_get_session.refresh(enrollment)
        return enrollment

    return _create_enrollment
