from sqlalchemy.ext.asyncio import AsyncSession

from profile.exc.exceptions import ProfileNotFoundError
from profile.repositories.profile_repository import ProfileRepository
from profile.schemas.schemas import ProfileRead


class ProfileService:
    def __init__(self, repo: ProfileRepository):
        self.repo = repo
        self.db = self.repo.db

    async def get_profile(self, user_id: int) -> ProfileRead:
        profile = await self.repo.get_profile(user_id)

        if profile is None:
            raise ProfileNotFoundError('Профиль не найден')

        validated_profile = ProfileRead.model_validate(profile)
        return validated_profile
