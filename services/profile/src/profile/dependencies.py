from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from profile.database.db import async_session
from profile.repositories.profile_repository import ProfileRepository
from profile.services.profile_service import ProfileService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def get_profile_service(
    db: AsyncSession = Depends(get_session),
) -> ProfileService:
    repository = ProfileRepository(db)
    return ProfileService(repository)
