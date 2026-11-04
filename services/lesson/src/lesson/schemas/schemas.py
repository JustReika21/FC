from typing import Annotated, List

from pydantic import BaseModel, ConfigDict, Field

from lesson.schemas.validators import ContentTypeValidator


class LessonBase(BaseModel):
    pass


class LessonCreateRequest(LessonBase):
    course_id: int = 0
    title: str
    position: Annotated[int, Field(ge=0, le=1000, default=1)]


class LessonCreateResponse(LessonBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class LessonPreview(LessonBase):
    id: int
    title: str
    position: int

    model_config = ConfigDict(from_attributes=True)


class LessonContentCreateRequest(LessonBase):
    content: str
    type: ContentTypeValidator
    position: Annotated[int, Field(ge=0, le=100, default=1)]


class LessonContentCreateResponse(LessonBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class LessonContent(LessonBase):
    id: int
    content: str
    type: str
    position: int

    model_config = ConfigDict(from_attributes=True)


class LessonFullView(LessonBase):
    id: int
    title: str
    position: int
    contents: List[LessonContent]

    model_config = ConfigDict(from_attributes=True)


class CurrentUser(LessonBase):
    id: int
    role: str = 'user'
