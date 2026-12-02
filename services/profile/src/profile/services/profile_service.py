from sqlalchemy.exc import IntegrityError

from profile.exc.exceptions import ProfileAccessDenied, ProfileNotFoundError, \
    ProfileUpdateError
from profile.repositories.profile_repository import ProfileRepository
from profile.schemas.schemas import ProfileRead, ProfileUpdateRequest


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

    async def update_profile(
            self,
            data: ProfileUpdateRequest,
            user_id: int,
    ) -> ProfileRead:
        profile = await self.repo.update_profile(user_id, data)
        if profile is None:
            raise ProfileNotFoundError('Профиль не найден')

        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise ProfileUpdateError('Произошла ошибка при обновлении профиля')

        validated_profile = ProfileRead.model_validate(profile)
        return validated_profile
