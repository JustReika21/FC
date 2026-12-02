from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from profile.database.models import Profile
from profile.schemas.schemas import ProfileUpdateRequest


class ProfileRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_profile(self, user_id: int) -> Profile | None:
        stmt = (
            select(Profile)
            .where(Profile.user_id == user_id)
        )
        return await self.db.scalar(stmt)

    async def update_profile(self, user_id: int, data: ProfileUpdateRequest) -> Profile | None:
        values = data.model_dump(exclude_unset=True)
        stmt = (
            update(Profile)
            .where(Profile.user_id == user_id)
            .values(**values)
            .returning(Profile)
        )
        return await self.db.scalar(stmt)
