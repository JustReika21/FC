from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from submission.database.models import Status


class SubmissionBase(BaseModel):
    pass


class SubmissionCreateRequest(SubmissionBase):
    lesson_id: int
    lesson_content_id: int
    code: str = Field(min_length=1)
    language: str = Field(min_length=1)

    @field_validator('language', mode='before')
    @classmethod
    def normalize_language(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().lower()
        return value


class SubmissionRead(SubmissionBase):
    id: int
    lesson_id: int
    lesson_content_id: int
    user_id: int
    code: str
    attempt: int
    execution_time_ms: int | None
    memory_bytes: int | None
    error_message: str | None
    total_passed: int
    status: str
    failed_test_id: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubmissionResultUpdate(SubmissionBase):
    status: Status
    execution_time_ms: int
    memory_bytes: int
    total_passed: int
    error_message: str | None = None
    failed_test_id: int | None = None


class CurrentUser(SubmissionBase):
    id: int
    role: str = 'user'
