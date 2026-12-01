from sqlalchemy.exc import IntegrityError

from profile.database.models import Profile
from profile.exc.exceptions import ProfileCreationError
from profile.rabbitmq.event_repository import ProfileEventRepository
from profile.schemas.schemas import UserCreated


class ProfileEventService:
    def __init__(self, repo: ProfileEventRepository):
        self.repo = repo
        self.db = repo.db

    async def create_profile(self, data: UserCreated) -> None:
        profile = Profile(
            user_id=data.user_id,
            username=data.username,
        )
        self.repo.create_profile(profile)

        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise ProfileCreationError('Произошла ошибка при обновлении решения')
