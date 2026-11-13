from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from submission.database.models import Status


class SubmissionBase(BaseModel):
    pass


class SubmissionCreateRequest(SubmissionBase):
    lesson_id: int
    lesson_content_id: int
    code: str = Field(min_length=1)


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
    execution_time_ms: int | None = Field(default=None, ge=0)
    memory_bytes: int | None = Field(default=None, ge=0)
    error_message: str | None = None
    total_passed: int = Field(default=0, ge=0)
    failed_test_id: int | None = Field(default=None, gt=0)
    completed_at: datetime | None = None


class CurrentUser(SubmissionBase):
    id: int
    role: str = 'user'
