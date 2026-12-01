from typing import Annotated

from pydantic import BeforeValidator, Field

from lesson.schemas.utils import normalize_content_type, strip_whitespace

LESSON_TITLE_MIN_LENGTH = 1
LESSON_TITLE_MAX_LENGTH = 64

TITLE = Annotated[
    str,
    BeforeValidator(strip_whitespace),
    Field(
        min_length=LESSON_TITLE_MIN_LENGTH,
        max_length=LESSON_TITLE_MAX_LENGTH,
    )
]


ContentTypeValidator = Annotated[
    str,
    BeforeValidator(normalize_content_type)
]
