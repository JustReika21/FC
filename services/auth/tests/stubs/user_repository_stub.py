from auth.database.models import RefreshToken, User
from auth.schemas.schemas import UserCreate, UserLogin
from sqlalchemy.ext.asyncio import AsyncSession

MAX_REFRESH_TOKENS_PER_USER = 5


class UserRepositoryStub:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_user(self, data: UserCreate) -> User:
        pass

    async def cleanup_refresh_tokens(self, user_id: int) -> None:
        pass

    async def delete_refresh_token(self, token: str) -> None:
        pass

    async def save_refresh_token_in_db(self, user_id, token: str) -> RefreshToken:
        pass

    async def get_user_by_name(self, data: UserCreate | UserLogin) -> User | None:
        pass

    async def get_user_by_id(self, user_id: int) -> User | None:
        pass

    async def get_refresh_token(self, token: str) -> RefreshToken | None:
        pass
