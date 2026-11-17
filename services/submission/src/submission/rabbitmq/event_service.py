from submission.rabbitmq.event_repository import SubmissionEventRepository


class SubmissionEventService:
    def __init__(self, repo: SubmissionEventRepository):
        self.repo = repo
        self.db = repo.db

    async def delete_submissions_by_lesson_id(self, lesson_id: int) -> None:
        await self.repo.delete_by_lesson_id(lesson_id)
        await self.db.commit()
