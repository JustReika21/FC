from typing import List

from pydantic import BaseModel, ConfigDict, model_validator

from course.schemas.cover import CourseCoverUpload
from course.schemas.validators import Title, Description


class CourseBase(BaseModel):
    pass


class CourseCreateRequest(CourseBase):
    title: Title
    description: Description
    cover: CourseCoverUpload | None = None


class CourseCreateResponse(CourseBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class CourseUpdateRequest(CourseBase):
    title: Title | None = None
    description: Description | None = None
    cover: CourseCoverUpload | None = None

    model_config = ConfigDict(extra='forbid')

    @model_validator(mode='after')
    def validate_update_fields(self):
        if not self.model_fields_set:
            raise ValueError('Укажите хотя бы одно поле для обновления')
        if any(
                field != 'cover' and getattr(self, field) is None
                for field in self.model_fields_set
        ):
            raise ValueError('Поля обновления не могут быть null')
        return self


class CoursePreview(CourseBase):
    id: int
    title: str
    description: str | None
    cover: str

    model_config = ConfigDict(from_attributes=True)


class PaginatedCoursePreview(CourseBase):
    courses: List[CoursePreview]
    total: int
    page: int
    limit: int
    pages: int

    model_config = ConfigDict(from_attributes=True)


class CourseRead(CourseBase):
    id: int
    author_id: int
    title: str
    total_lessons: int
    description: str | None

    model_config = ConfigDict(from_attributes=True)


class CurrentUser(CourseBase):
    id: int
    role: str = 'user'


class EnrollmentResponse(CourseBase):
    id: int
    
    model_config = ConfigDict(from_attributes=True)


class EnrollmentProgressData(CourseBase):
    total_lessons: int
    completed_lessons: int


class UserEnrollmentsRead(CourseBase):
    id: int
    title: str
    cover: str
    total_lessons: int
    lessons_completed: int


class PaginatedUserEnrollments(CourseBase):
    courses: List[UserEnrollmentsRead]
    total: int
    page: int
    limit: int
    pages: int
