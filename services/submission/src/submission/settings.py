from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    SUBMISSION_DB_ADMIN_URL: str = 'postgresql+asyncpg://default:default@localhost:5432/submission'

    model_config = SettingsConfigDict(
        env_file_encoding='utf-8',
        extra='ignore'
    )


settings = Settings()
