from sqlalchemy.ext.asyncio import AsyncSession

from profile.database.models import Profile


class ProfileEventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def create_profile(self, profile: Profile) -> None:
        self.db.add(profile)
