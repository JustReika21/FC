import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt
from auth.database.models import User
from auth.exc.exceptions import InvalidToken, TokenExpired
from auth.settings import settings

TOKEN_TYPE_FIELD = 'type'
ACCESS_TOKEN_TYPE = 'access'
REFRESH_TOKEN_TYPE = 'refresh'


@lru_cache
def _private_key() -> str:
    return settings.auth_jwt.private_key_path.read_text()


@lru_cache
def _public_key() -> str:
    return settings.auth_jwt.public_key_path.read_text()


def create_jwt(token_type: str, token_data: dict, expire_minutes: int) -> str:
    jwt_payload = {TOKEN_TYPE_FIELD: token_type, **token_data}
    return encode_jwt(jwt_payload, expire_minutes)


def create_access_token(user: User) -> str:
    return create_jwt(
        ACCESS_TOKEN_TYPE, {'sub': str(user.id), 'role': user.role.value},
        settings.auth_jwt.access_token_expire_minutes,
    )


def create_refresh_token(user: User) -> str:
    return create_jwt(
        REFRESH_TOKEN_TYPE,
        {'sub': str(user.id), 'role': user.role.value},
        settings.auth_jwt.refresh_token_expire_minutes,
    )


def validate_token_type(payload: dict, token_type: str) -> bool:
    if payload.get(TOKEN_TYPE_FIELD) == token_type:
        return True
    raise InvalidToken('Invalid token type')


def encode_jwt(payload: dict, expire_minutes: int = 15) -> str:
    now = datetime.now(timezone.utc)
    to_encode = {
        **payload,
        'iat': now,
        'exp': now + timedelta(minutes=expire_minutes),
        'jti': uuid.uuid4().hex,   # уникальность токена
    }
    return jwt.encode(
        to_encode, _private_key(), algorithm=settings.auth_jwt.algorithm
    )


def decode_jwt(encoded: str | bytes) -> dict:
    try:
        return jwt.decode(
            encoded,
            _public_key(),
            algorithms=[settings.auth_jwt.algorithm],
            options={'require': ['exp', 'sub', TOKEN_TYPE_FIELD]},
        )
    except jwt.ExpiredSignatureError:
        raise TokenExpired('Token is expired')
    except jwt.InvalidTokenError:
        raise InvalidToken('Invalid token')


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())


def validate_password(password: str, hashed_password: bytes) -> bool:
    return bcrypt.checkpw(password.encode(), hashed_password)
