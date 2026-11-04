from typing import List

from pydantic import BaseModel, ConfigDict

from course.schemas.validators import Title, Description


class CourseBase(BaseModel):
    pass


class CourseCreateRequest(CourseBase):
    title: Title
    description: Description
    # cover:


class CourseCreateResponse(CourseBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class CoursePreview(CourseBase):
    id: int
    title: str
    description: str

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
