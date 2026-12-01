from typing import Any, Coroutine

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from profile.database.models import Profile


class ProfileRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_profile(self, user_id: int) -> Profile:
        stmt = (
            select(Profile)
            .where(Profile.user_id == user_id)
        )
        return await self.db.scalar(stmt)
