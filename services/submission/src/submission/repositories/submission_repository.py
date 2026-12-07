from datetime import datetime

from sqlalchemy import Row, func, literal_column, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from submission.database.models import Status, Submission


# The fixed literal also matches the predicate of the partial index in prepared queries.
RUNNING_SUBMISSIONS = Submission.status == literal_column("'RUNNING'")
EXPIRED_SUBMISSION_MESSAGE = 'Истекло время ожидания проверки решения'


class SubmissionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def try_admit_pending(self, limit: int) -> bool:
        # Serialize the count and insertion until the caller commits or rolls back.
        lock = select(func.pg_try_advisory_xact_lock(func.hashtext('submission.admission')))
        if not await self.db.scalar(lock):
            return False
        pending = select(Submission.id).where(RUNNING_SUBMISSIONS).limit(limit).subquery()
        count = await self.db.scalar(select(func.count()).select_from(pending))
        return count < limit

    async def expire_pending(self, cutoff: datetime) -> None:
        stmt = (
            update(Submission)
            .where(RUNNING_SUBMISSIONS, Submission.created_at <= cutoff)
            .values(status=Status.SYSTEM_ERROR, error_message=EXPIRED_SUBMISSION_MESSAGE)
        )
        await self.db.execute(stmt)

    async def fail_pending(self, submission_id: int, message: str) -> None:
        stmt = (
            update(Submission)
            .where(Submission.id == submission_id, RUNNING_SUBMISSIONS)
            .values(status=Status.SYSTEM_ERROR, error_message=message)
        )
        await self.db.execute(stmt)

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
