from sqlalchemy.exc import IntegrityError

from submission.exc.exceptions import SubmissionUpdateError
from submission.rabbitmq.event_repository import SubmissionEventRepository
from submission.schemas.schemas import SubmissionResultUpdate
from submission.settings import settings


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
        try:
            await self.repo.update_result(submission_id, result, settings.submission_cutoff())
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise SubmissionUpdateError('Произошла ошибка при обновлении решения') from exc
