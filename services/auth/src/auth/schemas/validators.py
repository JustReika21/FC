from typing import Annotated

from pydantic import BeforeValidator, Field

from auth.schemas.utils import strip_whitespace

NAME_MIN_LENGTH = 2
NAME_MAX_LENGTH = 64

PASSWORD_MIN_LENGTH = 6
PASSWORD_MAX_LENGTH = 256

NAME = Annotated[
    str,
    BeforeValidator(strip_whitespace),
    Field(
        min_length=NAME_MIN_LENGTH,
        max_length=NAME_MAX_LENGTH,
    )
]

PASSWORD = Annotated[
    str,
    BeforeValidator(strip_whitespace),
    Field(
        min_length=PASSWORD_MIN_LENGTH,
        max_length=PASSWORD_MAX_LENGTH,
    )
]