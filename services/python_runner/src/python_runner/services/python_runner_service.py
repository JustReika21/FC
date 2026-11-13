from sqlalchemy.ext.asyncio import AsyncSession

from python_runner.repositories.python_runner_repository import PythonRunnerRepository

class PythonRunnerService:
    def __init__(self, repo: PythonRunnerRepository):
        self.repo = repo
        self.db = self.repo.db
