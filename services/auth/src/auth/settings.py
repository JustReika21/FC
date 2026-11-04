from pathlib import Path

from auth.schemas.schemas import AuthBase
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent

ACCESS_TOKEN_TTL = 15
REFRESH_TOKEN_TTL = 60 * 24 * 30


class AuthJWT(AuthBase):
    private_key_path: Path = BASE_DIR / 'certs/jwt-private.key'
    public_key_path: Path = BASE_DIR / 'certs/jwt-public.key'
    algorithm: str = 'RS256'
    access_token_expire_minutes: int = ACCESS_TOKEN_TTL
    refresh_token_expire_minutes: int = REFRESH_TOKEN_TTL


class Settings(BaseSettings):
    AUTH_DB_ADMIN_URL: str = 'postgresql+asyncpg://default:default@default-db:5432/default'

    auth_jwt: AuthJWT = AuthJWT()

    model_config = SettingsConfigDict(
        env_file_encoding='utf-8',
        extra='ignore'
    )

settings = Settings()
