from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from submission.database.db import async_session
from submission.repositories.submission_repository import SubmissionRepository
from submission.services.submission_service import SubmissionService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def get_submission_service(
    db: AsyncSession = Depends(get_session),
) -> SubmissionService:
    repository = SubmissionRepository(db)
    return SubmissionService(repository)
