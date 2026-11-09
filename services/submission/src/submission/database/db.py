from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from submission.settings import settings

engine = create_async_engine(settings.SUBMISSION_DB_ADMIN_URL)
async_session = async_sessionmaker(engine, expire_on_commit=False)
