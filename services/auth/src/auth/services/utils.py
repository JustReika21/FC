import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt
from platform_identity import access_identity, decode_token
from auth.database.models import User
from auth.exc.exceptions import InvalidToken, TokenExpired
from auth.schemas.validators import PASSWORD_BCRYPT_MAX_BYTES
from auth.settings import settings

TOKEN_TYPE_FIELD = 'type'
ACCESS_TOKEN_TYPE = 'access'
REFRESH_TOKEN_TYPE = 'refresh'


@lru_cache
def _private_key() -> str:
    return settings.auth_jwt.private_key_path.read_text()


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
    raise InvalidToken('Неверный тип токена')


def encode_jwt(payload: dict, expire_minutes: int = 15) -> str:
    now = datetime.now(timezone.utc)
    to_encode = {
        **payload,
        'iat': now,
        'exp': now + timedelta(minutes=expire_minutes),
        'jti': uuid.uuid4().hex,
    }
    return jwt.encode(
        to_encode, _private_key(), algorithm="RS256",
        headers={"kid": settings.jwt_signing_kid}
    )


def decode_jwt(encoded: str | bytes) -> dict:
    try:
        payload = decode_token(encoded)
        if payload['type'] == ACCESS_TOKEN_TYPE:
            access_identity(payload)
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenExpired('Срок действия токена истёк')
    except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError):
        raise InvalidToken('Недействительный токен')


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())


def validate_password(password: str, hashed_password: bytes) -> bool:
    try:
        encoded = password.encode('utf-8')
    except UnicodeEncodeError:
        return False
    # Старые версии bcrypt учитывали только первые 72 байта при создании хеша.
    return bcrypt.checkpw(encoded[:PASSWORD_BCRYPT_MAX_BYTES], hashed_password)
