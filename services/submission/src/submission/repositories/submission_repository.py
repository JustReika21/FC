from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from submission.database.models import Submission


class SubmissionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_last_attempt(self, lesson_content_id: int, user_id: int) -> int:
        stmt = (
            select(func.max(Submission.attempt))
            .where(
                Submission.user_id == user_id,
                Submission.lesson_content_id == lesson_content_id,
            )
        )
        return await self.db.scalar(stmt) or 0

    def create_submission(self, submission: Submission) -> Submission:
        self.db.add(submission)
        return submission
