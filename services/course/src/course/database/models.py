from sqlalchemy import String, Text, UniqueConstraint, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase, relationship
from sqlalchemy.sql.schema import ForeignKey

from course.settings import DEFAULT_COURSE_COVER


class Base(DeclarativeBase):
    pass


class Course(Base):
    __tablename__ = 'course'

    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(nullable=False)
    title: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(String(4096), nullable=True)
    total_lessons: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    cover_filename: Mapped[str] = mapped_column(Text, nullable=False, server_default=DEFAULT_COURSE_COVER)
    enrollments: Mapped[list['Enrollment']] = relationship(
        back_populates='course',
        order_by='Enrollment.id',
        cascade='all, delete-orphan',
    )


class Enrollment(Base):
    __tablename__ = 'enrollment'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(index=True, nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey('course.id'), nullable=False)
    completed_lessons: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    course: Mapped['Course'] = relationship(back_populates='enrollments')

    __table_args__ = (
        UniqueConstraint('course_id', 'user_id', name='course_id_user_id_idx'),
    )
