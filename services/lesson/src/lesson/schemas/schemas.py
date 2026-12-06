from typing import Annotated, List

from pydantic import BaseModel, ConfigDict, Field, model_validator

from lesson.schemas.validators import ContentTypeValidator, TITLE


class LessonBase(BaseModel):
    pass


class LessonCreateRequest(LessonBase):
    title: TITLE
    position: Annotated[int, Field(ge=0, le=1000, default=1)]


class LessonCreateResponse(LessonBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class LessonPreview(LessonBase):
    id: int
    title: str
    position: int

    model_config = ConfigDict(from_attributes=True)


class LessonUpdateRequest(LessonBase):
    title: TITLE


class LessonUpdateResponse(LessonBase):
    title: str

    model_config = ConfigDict(from_attributes=True)


class LessonContentCreateRequest(LessonBase):
    content: str
    type: ContentTypeValidator
    position: Annotated[int, Field(ge=0, le=100, default=1)]
    default_code: str | None = None


class LessonContentCreateResponse(LessonBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class LessonContentUpdateRequest(LessonBase):
    content: str | None = None
    type: ContentTypeValidator | None = None
    default_code: str | None = None


class LessonContentUpdateResponse(LessonBase):
    content: str
    type: str
    position: int
    default_code: str | None

    model_config = ConfigDict(from_attributes=True)


class LessonContent(LessonBase):
    id: int
    content: str
    type: str
    position: int
    default_code: str | None = None

    model_config = ConfigDict(from_attributes=True)


class LessonFullView(LessonBase):
    id: int
    title: str
    position: int
    completed: bool
    contents: List[LessonContent]

    model_config = ConfigDict(from_attributes=True)
    
    
class LessonTestCaseCreate(LessonBase):
    input: str
    output: str


class LessonTestCaseRead(LessonTestCaseCreate):
    id: int
    position: int

    model_config = ConfigDict(from_attributes=True)


class LessonTestCasePosition(LessonBase):
    position: Annotated[int, Field(ge=1)]


class LessonTestCaseWrite(LessonBase):
    input: str | None = None
    output: str | None = None
    position: Annotated[int | None, Field(ge=1)] = None

    model_config = ConfigDict(extra='forbid')

    @model_validator(mode='after')
    def validate_update_fields(self):
        if not self.model_fields_set:
            raise ValueError('Укажите хотя бы одно поле для обновления')
        if any(
            getattr(self, field) is None
            for field in self.model_fields_set
        ):
            raise ValueError('Поля обновления не могут быть null')
        return self


class LessonTestCaseSetWrite(LessonBase):
    test_cases: list[LessonTestCaseCreate] = Field(min_length=1)


class LessonTestCaseSet(LessonBase):
    test_cases: list[LessonTestCaseRead]


class PaginatedLessonTestCaseSet(LessonBase):
    test_cases: list[LessonTestCaseRead]
    total: int
    page: int
    limit: int
    pages: int


class CurrentUser(LessonBase):
    id: int
    role: str = 'user'
