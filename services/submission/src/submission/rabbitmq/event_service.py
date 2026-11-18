from sqlalchemy.exc import IntegrityError

from submission.exc.exceptions import SubmissionNotFound, SubmissionUpdateError
from submission.rabbitmq.event_repository import SubmissionEventRepository
from submission.schemas.schemas import SubmissionResultUpdate


class SubmissionEventService:
    def __init__(self, repo: SubmissionEventRepository):
        self.repo = repo
        self.db = repo.db

    async def delete_submissions_by_lesson_id(self, lesson_id: int) -> None:
        await self.repo.delete_by_lesson_id(lesson_id)
        await self.db.commit()

    async def update_submission_result(
            self,
            submission_id: int,
            result: SubmissionResultUpdate,
    ) -> None:
        submission = await self.repo.get_submission(submission_id)
        if not submission:
            raise SubmissionNotFound('Решение не найдено')

        updated_submission = await self.repo.update_result(submission, result)

        try:
            await self.db.commit()
            await self.db.refresh(updated_submission)
        except IntegrityError:
            await self.db.rollback()
            raise SubmissionUpdateError('Произошла ошибка при обновлении решения')
