import enum

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class ContentType(enum.Enum):
    TEXT = 'text'
    PYTHON = 'python'
    JAVA = 'java'


class Lesson(Base):
    __tablename__ = 'lesson'

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(64), nullable=False)
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    contents: Mapped[list['LessonContent']] = relationship(
        back_populates='lesson',
        order_by='LessonContent.position',
        cascade='all, delete-orphan',
        passive_deletes=True,
    )

    __table_args__ = (
        UniqueConstraint('course_id', 'position', name='course_id_position_idx'),
    )


class LessonContent(Base):
    __tablename__ = 'lesson_content'

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey('lesson.id', ondelete='CASCADE'), index=True, nullable=False
    )
    content: Mapped[str] = mapped_column(nullable=False)
    type: Mapped[ContentType] = mapped_column(
        Enum(ContentType), default=ContentType.TEXT, nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    default_code: Mapped[str | None] = mapped_column(nullable=True)
    lesson: Mapped['Lesson'] = relationship(back_populates='contents')
    test_cases: Mapped[list['LessonTestCase']] = relationship(
        back_populates='lesson_content',
        order_by='LessonTestCase.position',
        cascade='all, delete-orphan',
        passive_deletes=True,
    )


class LessonTestCase(Base):
    __tablename__ = 'lesson_test_case'

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_content_id: Mapped[int] = mapped_column(
        ForeignKey('lesson_content.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    input: Mapped[str] = mapped_column(nullable=False)
    output: Mapped[str] = mapped_column(nullable=False)
    lesson_content: Mapped['LessonContent'] = relationship(back_populates='test_cases')

    __table_args__ = (
        CheckConstraint('position > 0', name='lesson_test_case_position_positive'),
    )


class UserLessonComplete(Base):
    __tablename__ = 'user_lesson_complete'
    user_id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey('lesson.id', ondelete='CASCADE'), primary_key=True, index=True, nullable=False
    )
    course_id: Mapped[int] = mapped_column(primary_key=True)
