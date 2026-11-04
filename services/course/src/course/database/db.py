from course.settings import settings
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

engine = create_async_engine(settings.COURSE_DB_ADMIN_URL)

async_session = async_sessionmaker(engine, expire_on_commit=False)
