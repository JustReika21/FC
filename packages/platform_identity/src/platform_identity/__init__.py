"""Проверка подписанных токенов образовательной платформы."""
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


@lru_cache
def load_public_key(path: Path):
    return load_pem_public_key(path.read_bytes())


def decode_token(token: str | bytes) -> dict:
    kid = jwt.get_unverified_header(token).get('kid')
    if not isinstance(kid, str) or not kid:
        raise jwt.InvalidTokenError('Требуется идентификатор ключа подписи')
    if kid != os.getenv('JWT_SIGNING_KID', 'primary'):
        raise jwt.InvalidTokenError('Неизвестный ключ подписи')

    public_key_path = Path(os.getenv('JWT_PUBLIC_KEY_FILE', '/run/jwt/jwt-public.pem'))
    return jwt.decode(token, load_public_key(public_key_path), algorithms=['RS256'],
                      options={'require': ['exp', 'sub', 'type']})


@dataclass(frozen=True)
class Identity:
    id: int
    role: str


def access_identity(payload: dict) -> Identity:
    subject = payload.get('sub')
    role = payload.get('role')
    if (payload.get('type') != 'access' or not isinstance(subject, str)
            or not re.fullmatch(r'[1-9][0-9]{0,18}', subject)
            or role not in ('admin', 'user')):
        raise jwt.InvalidTokenError('Некорректные данные пользователя')
    return Identity(int(subject), role)


def authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False)),
) -> Identity:
    if credentials:
        try:
            return access_identity(decode_token(credentials.credentials))
        except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
            pass
    raise HTTPException(
        401,
        'Требуется действительный токен доступа',
        headers={'WWW-Authenticate': 'Bearer'}
    )
