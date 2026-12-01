from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from auth.database.models import User
from auth.exc.exceptions import (InvalidToken, TokenNotFound,
                                 UserCreationError, UserLoginError,
                                 UserNotFound)
from auth.rabbitmq.producer import AuthProducer
from auth.repositories.repository import UserRepository
from auth.schemas.schemas import TokenInfo, UserCreate, UserLogin, UserRead
from auth.services.utils import (REFRESH_TOKEN_TYPE, create_access_token,
                                 decode_jwt, validate_password,
                                 validate_token_type, hash_password)


class UserService:
    def __init__(
            self,
            user_repository: UserRepository,
            producer: AuthProducer,
    ):
        self.user_repository = user_repository
        self.db = self.user_repository.db

        self.producer = producer

    async def create_user(self, data: UserCreate) -> None:
        if await self.user_repository.get_user_by_email(data.email):
            raise UserCreationError('Пользователь с таким адресом электронной почты уже существует')
        password_hash = await run_in_threadpool(hash_password, data.password)
        try:
            user = await self.user_repository.create_user(data, password_hash)
            await self.db.commit()
            await self.db.refresh(user)
        except IntegrityError:
            await self.db.rollback()
            raise UserCreationError('Пользователь с таким адресом электронной почты уже существует')

        await self.producer.publish(
            f'user.created',
            message={
                'user_id': user.id,
                'username': data.username,
            },
        )

    async def validate_auth_user(self, data: UserLogin) -> User:
        user = await self.user_repository.get_user_by_email(data.email)
        if not user:
            raise UserLoginError('Данные не верны')

        password_is_correct = await run_in_threadpool(validate_password, data.password, user.password)
        if not password_is_correct:
            raise UserLoginError('Данные не верны')
        return user

    async def get_user(self, user_id: int) -> User:
        user = await self.user_repository.get_user_by_id(user_id)
        if not user:
            raise UserNotFound('Пользователь не найден')
        return user

    async def get_auth_user(self, token: str, token_type: str) -> User:
        payload = decode_jwt(token)
        validate_token_type(payload, token_type)
        return await self.get_user(self._user_id_from(payload))

    def _user_id_from(self, payload: dict) -> int:
        try:
            return int(payload['sub'])
        except (KeyError, ValueError, TypeError):
            raise InvalidToken('Невалидный токен')

    async def refresh(self, refresh_token: str) -> TokenInfo:
        if not refresh_token:
            raise TokenNotFound('Токен не найден')
        user_id = await self.validate_refresh_token(refresh_token)

        user = await self.get_user(user_id)
        access_token = create_access_token(user)

        return TokenInfo(access_token=access_token)

    async def save_refresh_token(self, user_id: int, token: str) -> None:
        try:
            await self.user_repository.cleanup_refresh_tokens(user_id)
            token = await self.user_repository.save_refresh_token_in_db(user_id, token)
            await self.db.commit()
            await self.db.refresh(token)
        except IntegrityError:
            await self.db.rollback()
            raise UserLoginError('Ошибка входа')

    async def delete_refresh_token(self, token: str) -> None:
        if token:
            await self.user_repository.delete_refresh_token(token)
            await self.db.commit()

    async def validate_refresh_token(self, token: str) -> int:
        payload = decode_jwt(token)
        validate_token_type(payload, REFRESH_TOKEN_TYPE)

        stored = await self.user_repository.get_refresh_token(token)
        if not stored:
            raise InvalidToken('Невалидный токен')
        if stored.expires_at < datetime.now(timezone.utc):
            raise InvalidToken('Токен истек')
        return self._user_id_from(payload)

    async def validate_refresh_token_for_websocket(self, refresh_token: str | None) -> UserRead:
        if not refresh_token:
            raise TokenNotFound('Токен не найден')
        user_id = await self.validate_refresh_token(refresh_token)
        user = await self.get_user(user_id)
        return UserRead.model_validate(user)
