from sqlalchemy.ext.asyncio import AsyncSession

from profile.repositories.profile_repository import ProfileRepository

class ProfileService:
    def __init__(self, repo: ProfileRepository):
        self.repo = repo
        self.db = self.repo.db
