import enum
from datetime import datetime

from auth.database.db import Base
from sqlalchemy import DateTime, String, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column

class RoleNames(enum.Enum):
    USER = 'user'
    ADMIN = 'admin'


class User(Base):
    __tablename__ = 'user'

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(
        String(254), nullable=False, unique=True, index=True
    )
    password: Mapped[bytes] = mapped_column(nullable=False)
    role: Mapped[int] = mapped_column(Enum(RoleNames), default=RoleNames.USER, nullable=False)


class RefreshToken(Base):
    __tablename__ = 'refresh_token'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True
    )
    token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
