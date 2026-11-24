from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from submission.database.models import Status, Submission
from submission.schemas.schemas import SubmissionResultUpdate


class SubmissionEventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def delete_by_lesson_id(self, lesson_id: int) -> None:
        stmt = delete(Submission).where(Submission.lesson_id == lesson_id)
        await self.db.execute(stmt)

    async def get_submission(self, submission_id: int) -> Submission:
        stmt = select(Submission).where(Submission.id == submission_id)
        return await self.db.scalar(stmt)

    async def update_result(
            self,
            submission: Submission,
            result: SubmissionResultUpdate,
    ) -> Submission | None:
        fields = result.model_dump(exclude_unset=True)
        fields['wrong_answer_details'] = (
            fields.get('wrong_answer_details') if result.status == Status.WRONG_ANSWER else None
        )
        for field, value in fields.items():
            setattr(submission, field, value)
        return submission
