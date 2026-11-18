from sqlalchemy.exc import IntegrityError

from submission.clients.lesson_client import LessonClient

from submission.database.models import Submission
from submission.exc.exceptions import SubmissionCreationError
from submission.repositories.submission_repository import SubmissionRepository
from submission.schemas.schemas import (
    CurrentUser,
    SubmissionCreateRequest,
    SubmissionRead,
)
from submission.rabbitmq.producer import SubmissionProducer


class SubmissionService:
    def __init__(
            self,
            repo: SubmissionRepository,
            lesson_client: LessonClient,
            producer: SubmissionProducer,
    ):
        self.repo = repo
        self.db = repo.db
        self.lesson_client = lesson_client
        self.producer = producer

    async def create_submission(
            self,
            data: SubmissionCreateRequest,
            user: CurrentUser,
    ) -> SubmissionRead:
        await self.lesson_client.has_access_to_lesson(data.lesson_id, data.lesson_content_id, user.id)
        last_attempt = await self.repo.get_last_attempt(data.lesson_content_id, user.id)

        raw_submission = Submission(
            lesson_id=data.lesson_id,
            lesson_content_id=data.lesson_content_id,
            user_id=user.id,
            code=data.code,
            attempt=last_attempt + 1,
        )

        submission = self.repo.create_submission(raw_submission)
        saved_submission = await self._save_submission(submission)

        validated_submission = SubmissionRead.model_validate(saved_submission)
        await self.producer.publish(
            f'submission.created.{data.language}',
            message={
                'submission_id': saved_submission.id,
                'code': saved_submission.code,
                'lesson_id': saved_submission.lesson_id,
                'lesson_content_id': saved_submission.lesson_content_id,
            },
        )
        return validated_submission


    async def _save_submission(self, submission: Submission) -> Submission:
        try:
            await self.db.commit()
            await self.db.refresh(submission)
            return submission
        except IntegrityError:
            await self.db.rollback()
            raise SubmissionCreationError('Произошла ошибка при создании решения')
