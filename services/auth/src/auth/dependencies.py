from auth.database.db import async_session
from auth.rabbitmq.producer import AuthProducer
from auth.repositories.repository import UserRepository
from auth.services.service import UserService
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import HTTPConnection


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session

def get_user_repository(db: AsyncSession = Depends(get_session)) -> UserRepository:
    return UserRepository(db)

def get_auth_producer(conn: HTTPConnection) -> AuthProducer:
    return AuthProducer(conn.app.state.rabbit.auth_exchange)

def get_user_service(
        repository: UserRepository = Depends(get_user_repository),
        producer: AuthProducer = Depends(get_auth_producer)
) -> UserService:
    return UserService(repository, producer)
