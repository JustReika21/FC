from datetime import datetime

from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from submission.database.models import Status, Submission
from submission.repositories.submission_repository import RUNNING_SUBMISSIONS
from submission.schemas.schemas import SubmissionResultUpdate


class SubmissionEventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def delete_by_lesson_id(self, lesson_id: int) -> None:
        stmt = delete(Submission).where(Submission.lesson_id == lesson_id)
        await self.db.execute(stmt)

    async def update_result(
            self,
            submission_id: int,
            result: SubmissionResultUpdate,
            cutoff: datetime | None,
    ) -> None:
        fields = result.model_dump(exclude_unset=True)
        fields['wrong_answer_details'] = (
            fields.get('wrong_answer_details') if result.status == Status.WRONG_ANSWER else None
        )
        stmt = update(Submission).where(Submission.id == submission_id, RUNNING_SUBMISSIONS)
        if cutoff is not None:
            stmt = stmt.where(Submission.created_at > cutoff)
        await self.db.execute(stmt.values(**fields))
