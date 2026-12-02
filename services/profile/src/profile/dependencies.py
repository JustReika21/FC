from contextlib import asynccontextmanager

from fastapi import Depends
from platform_identity import Identity, authenticated_user
from sqlalchemy.ext.asyncio import AsyncSession

from profile.database.db import async_session
from profile.rabbitmq.event_repository import ProfileEventRepository
from profile.rabbitmq.event_service import ProfileEventService
from profile.rabbitmq.profile_dispatcher import ProfileDispatcher
from profile.repositories.profile_repository import ProfileRepository
from profile.schemas.schemas import CurrentUser
from profile.services.profile_service import ProfileService


@asynccontextmanager
async def session_context():
    async with async_session() as session:
        yield session


async def get_session() -> AsyncSession:
    async with session_context() as session:
        yield session


def create_profile_dispatcher(session: AsyncSession) -> ProfileDispatcher:
    repository = ProfileEventRepository(session)
    service = ProfileEventService(repository)
    return ProfileDispatcher(service)


def get_profile_service(
    db: AsyncSession = Depends(get_session),
) -> ProfileService:
    repository = ProfileRepository(db)
    return ProfileService(repository)

async def get_current_user(identity: Identity = Depends(authenticated_user)) -> CurrentUser:
    return CurrentUser(id=identity.id, role=identity.role)
