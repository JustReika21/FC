from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from python_runner.database.db import async_session
from python_runner.repositories.python_runner_repository import PythonRunnerRepository
from python_runner.services.python_runner_service import PythonRunnerService


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def get_python_runner_service(
    db: AsyncSession = Depends(get_session),
) -> PythonRunnerService:
    repository = PythonRunnerRepository(db)
    return PythonRunnerService(repository)
