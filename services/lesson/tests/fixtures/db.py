import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, \
    async_sessionmaker, create_async_engine

from lesson.database.models import Base
from lesson.settings import settings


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
