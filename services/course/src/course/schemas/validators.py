from typing import Annotated

from pydantic import Field, BeforeValidator

from course.schemas.utils import strip_whitespace


Title = Annotated[
    str,
    Field(min_length=2, max_length=64),
    BeforeValidator(strip_whitespace)
]


Description = Annotated[
    str | None,
    Field(max_length=4096),
    BeforeValidator(strip_whitespace)
]
