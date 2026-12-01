from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from profile.database.models import Profile


class ProfileRepository:
    def __init__(self, db: AsyncSession):
        self.db = db
