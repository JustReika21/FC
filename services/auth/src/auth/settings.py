from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from auth.schemas.schemas import AuthBase


ACCESS_TOKEN_TTL = 15
REFRESH_TOKEN_TTL = 60 * 24 * 30


class AuthJWT(AuthBase):
    private_key_path: Path = Path('/run/secrets/jwt_private')
    access_token_expire_minutes: int = ACCESS_TOKEN_TTL
    refresh_token_expire_minutes: int = REFRESH_TOKEN_TTL


class Settings(BaseSettings):
    AUTH_DB_ADMIN_URL: str = 'postgresql+asyncpg://default:default@default-db:5432/default'
    RABBITMQ_URL: str = 'amqp://default:default@rabbitmq:5672/default'

    refresh_cookie_secure: bool = False
    auth_public_origin: str = ''
    jwt_signing_kid: str = 'primary'
    auth_jwt: AuthJWT = AuthJWT()

    model_config = SettingsConfigDict(
        env_nested_delimiter='__',
        env_file_encoding='utf-8',
        extra='ignore'
    )

settings = Settings()
