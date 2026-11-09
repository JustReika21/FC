from sqlalchemy.ext.asyncio import AsyncSession


class SubmissionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db
