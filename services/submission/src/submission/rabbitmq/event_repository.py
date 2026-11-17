from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from submission.database.models import Submission


class SubmissionEventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def delete_by_lesson_id(self, lesson_id: int) -> None:
        stmt = delete(Submission).where(Submission.lesson_id == lesson_id)
        await self.db.execute(stmt)
