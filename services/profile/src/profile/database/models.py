from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Profile(Base):
    __tablename__ = 'profile'

    user_id: Mapped[int] = mapped_column(primary_key=True)
    bio: Mapped[str] = mapped_column(String(2048), nullable=True)
