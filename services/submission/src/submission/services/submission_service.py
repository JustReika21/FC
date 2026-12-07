from sqlalchemy.exc import IntegrityError

from submission.clients.lesson_client import LessonClient

from submission.database.models import Submission
from submission.exc.exceptions import (
    SubmissionCreationError,
    SubmissionNotFound,
    SubmissionPublicationError,
    SubmissionUnavailable,
)
from submission.repositories.submission_repository import SubmissionRepository
from submission.schemas.schemas import (
    CurrentUser,
    SubmissionCreateRequest,
    SubmissionPreview,
    SubmissionRead,
)
from submission.rabbitmq.producer import SubmissionProducer
from submission.services.admission import SubmissionAdmission


class SubmissionService:
    def __init__(
            self,
            repo: SubmissionRepository,
            lesson_client: LessonClient,
            producer: SubmissionProducer,
            admission: SubmissionAdmission,
    ):
        self.repo = repo
        self.db = repo.db
        self.lesson_client = lesson_client
        self.producer = producer
        self.admission = admission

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
        self.admission.validate_request(data)
        await self.lesson_client.has_access_to_lesson(course_id, lesson_id, lesson_content_id, authorization)
        deadline_seconds = None
        if self.admission.requires_runner:
            await self.admission.require_ready_runner()
            limit = self.admission.settings.SUBMISSION_MAX_PENDING
            await self.producer.require_queue_capacity(limit)
            if not await self.repo.try_admit_pending(limit):
                await self.db.rollback()
                raise SubmissionUnavailable('Не удалось принять решение на проверку. Попробуйте позже')
            deadline_seconds = self.admission.settings.SUBMISSION_TIMEOUT_SECONDS

        last_attempt = await self.repo.get_last_attempt(lesson_content_id, user.id)

        raw_submission = Submission(
            lesson_id=lesson_id,
            lesson_content_id=lesson_content_id,
            user_id=user.id,
            code=data.code,
            attempt=last_attempt + 1,
        )

        submission = self.repo.create_submission(raw_submission)
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise SubmissionCreationError('Произошла ошибка при создании решения') from exc

        try:
            await self.producer.publish(
                f'submission.created.{data.language}',
                message={
                    'submission_id': submission.id,
                    'code': submission.code,
                    'lesson_id': submission.lesson_id,
                    'lesson_content_id': submission.lesson_content_id,
                },
                deadline_seconds=deadline_seconds,
            )
        except SubmissionPublicationError as exc:
            await self.repo.fail_pending(submission.id, str(exc))
            await self.db.commit()
            raise

        return SubmissionRead.model_validate(submission)
