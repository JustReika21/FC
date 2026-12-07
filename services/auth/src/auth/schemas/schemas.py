from datetime import datetime

from pydantic import BaseModel, ConfigDict

from auth.schemas.validators import EMAIL, NAME, PASSWORD, REGISTRATION_EMAIL, REGISTRATION_PASSWORD


class AuthBase(BaseModel):
    pass


class UserCreate(AuthBase):
    email: REGISTRATION_EMAIL
    username: NAME
    password: REGISTRATION_PASSWORD


class UserLogin(AuthBase):
    email: EMAIL
    password: PASSWORD


class UserRead(AuthBase):
    id: int
    email: str
    model_config = ConfigDict(from_attributes=True)


class TokenInfo(AuthBase):
    access_token: str
    refresh_token: str | None = None
    token_type: str = 'Bearer'


class RefreshTokenCreate(AuthBase):
    user_id: int
    token: str
    expires_at: datetime
