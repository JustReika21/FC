from sqlalchemy import Row, func, select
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

    async def get_owned_submission(self, submission_id: int, user_id: int) -> Submission | None:
        stmt = select(Submission).where(
            Submission.id == submission_id,
            Submission.user_id == user_id,
        )
        return await self.db.scalar(stmt)

    async def submission_previews(self, lesson_content_id: int, user_id: int) -> list[Row]:
        stmt = (
            select(
                Submission.id,
                Submission.lesson_content_id,
                Submission.attempt,
                Submission.status,
                Submission.created_at,
            )
            .where(Submission.lesson_content_id == lesson_content_id, Submission.user_id == user_id)
            .order_by(Submission.attempt.desc())
        )
        return list((await self.db.execute(stmt)).all())

    def create_submission(self, submission: Submission) -> Submission:
        self.db.add(submission)
        return submission
