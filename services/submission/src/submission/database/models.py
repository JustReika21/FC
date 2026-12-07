import enum
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    Index,
    Integer,
    JSON,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Status(enum.Enum):
    RUNNING = 'running'
    ACCEPTED = 'accepted'
    WRONG_ANSWER = 'wrong_answer'
    COMPILATION_ERROR = 'compilation_error'
    RUNTIME_ERROR = 'runtime_error'
    TIME_LIMIT_EXCEEDED = 'time_limit_exceeded'
    MEMORY_LIMIT_EXCEEDED = 'memory_limit_exceeded'
    SYSTEM_ERROR = 'system_error'


class Submission(Base):
    __tablename__ = 'submission'

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(nullable=False)
    lesson_content_id: Mapped[int] = mapped_column(nullable=False)
    user_id: Mapped[int] = mapped_column(nullable=False)
    attempt: Mapped[int] = mapped_column(nullable=False)
    code: Mapped[str] = mapped_column(nullable=False)
    execution_time_ms: Mapped[int | None] = mapped_column(nullable=False, default=0)
    memory_bytes: Mapped[int | None] = mapped_column(nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(nullable=True)
    total_passed: Mapped[int] = mapped_column(nullable=False, default=0)
    status: Mapped[Status] = mapped_column(
        Enum(Status),
        nullable=False,
        default=Status.RUNNING,
    )
    failed_test_position: Mapped[int | None] = mapped_column(nullable=True)
    wrong_answer_details: Mapped[dict | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        Index(
            'ix_submission_user_content_created',
            'user_id',
            'lesson_content_id',
            'created_at',
        ),
        Index(
            'ix_submission_running_created',
            'created_at',
            postgresql_where=text("status = 'RUNNING'"),
        ),
    )
