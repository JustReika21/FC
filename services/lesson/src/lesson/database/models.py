import enum

from sqlalchemy import String, SmallInteger, UniqueConstraint, Enum, ForeignKey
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
    )

    __table_args__ = (
        UniqueConstraint('course_id', 'position', name='course_id_position_idx'),
    )


class LessonContent(Base):
    __tablename__ = 'lesson_content'

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey('lesson.id'), index=True, nullable=False
    )
    content: Mapped[str] = mapped_column(nullable=False)
    type: Mapped[ContentType] = mapped_column(
        Enum(ContentType), default=ContentType.TEXT, nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    lesson: Mapped['Lesson'] = relationship(back_populates='contents')


class UserLessonComplete(Base):
    __tablename__ = 'user_lesson_complete'
    user_id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey('lesson.id'), primary_key=True, index=True, nullable=False
    )
    course_id: Mapped[int] = mapped_column(primary_key=True)

