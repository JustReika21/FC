from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_COURSE_COVER = 'default.jpg'


class Settings(BaseSettings):
    COURSE_DB_ADMIN_URL: str = 'postgresql+asyncpg://default:default@default-db:5432/default'
    RABBITMQ_URL: str = 'amqp://default:default@rabbitmq:5672/default'
    COURSE_COVER_DIR: Path = Path('covers')

    model_config = SettingsConfigDict(
        env_file_encoding='utf-8',
        extra='ignore'
    )


settings = Settings()
