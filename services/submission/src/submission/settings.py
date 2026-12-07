from datetime import UTC, datetime, timedelta

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    SUBMISSION_DB_ADMIN_URL: str = 'postgresql+asyncpg://default:default@localhost:5432/submission'
    RABBITMQ_URL: str = 'amqp://default:default@rabbitmq:5672/default'
    SUBMISSION_RUNNER_READY_URL: HttpUrl | None = None
    SUBMISSION_MAX_SOURCE_BYTES: int = Field(default=256 * 1024, gt=0, le=256 * 1024)
    SUBMISSION_MAX_PENDING: int = Field(default=4, gt=0)
    SUBMISSION_TIMEOUT_SECONDS: int = Field(default=600, gt=0, le=86400)

    model_config = SettingsConfigDict(
        env_file_encoding='utf-8',
        extra='ignore',
    )

    def submission_cutoff(self) -> datetime | None:
        if self.SUBMISSION_RUNNER_READY_URL is None:
            return None
        return datetime.now(UTC) - timedelta(seconds=self.SUBMISSION_TIMEOUT_SECONDS)


settings = Settings()
