from sqlalchemy.exc import IntegrityError

from submission.clients.lesson_client import LessonClient

from submission.database.models import Submission
from submission.exc.exceptions import SubmissionCreationError, SubmissionNotFound
from submission.repositories.submission_repository import SubmissionRepository
from submission.schemas.schemas import (
    CurrentUser,
    SubmissionCreateRequest,
    SubmissionPreview,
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

    async def get_submission(self, submission_id: int, user: CurrentUser) -> SubmissionRead:
        submission = await self.repo.get_owned_submission(submission_id, user.id)
        if submission is None:
            raise SubmissionNotFound('Решение не найдено')
        return SubmissionRead.model_validate(submission)

    async def submission_previews(
            self,
            course_id: int,
            lesson_id: int,
            lesson_content_id: int,
            user: CurrentUser,
            authorization: str,
    ) -> list[SubmissionPreview]:
        await self.lesson_client.has_access_to_lesson(course_id, lesson_id, lesson_content_id, authorization)
        previews = await self.repo.submission_previews(lesson_content_id, user.id)
        return [SubmissionPreview.model_validate(preview) for preview in previews]

    async def create_submission(
            self,
            course_id: int,
            lesson_id: int,
            lesson_content_id: int,
            data: SubmissionCreateRequest,
            user: CurrentUser,
            authorization: str,
    ) -> SubmissionRead:
        await self.lesson_client.has_access_to_lesson(course_id, lesson_id, lesson_content_id, authorization)
        last_attempt = await self.repo.get_last_attempt(lesson_content_id, user.id)

        raw_submission = Submission(
            lesson_id=lesson_id,
            lesson_content_id=lesson_content_id,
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
