from submission.repositories.submission_repository import SubmissionRepository

class SubmissionService:
    def __init__(self, repo: SubmissionRepository):
        self.repo = repo
        self.db = self.repo.db
