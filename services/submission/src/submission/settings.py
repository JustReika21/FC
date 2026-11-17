from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    SUBMISSION_DB_ADMIN_URL: str = 'postgresql+asyncpg://default:default@localhost:5432/submission'
    RABBITMQ_URL: str = 'amqp://default:default@rabbitmq:5672/default'

    model_config = SettingsConfigDict(
        env_file_encoding='utf-8',
        extra='ignore'
    )


settings = Settings()
