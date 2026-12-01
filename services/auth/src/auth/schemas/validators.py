from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, Field, StringConstraints

from auth.schemas.utils import strip_whitespace, validate_registration_email

EMAIL_MAX_LENGTH = 254
NAME_MAX_LENGTH = 64
PASSWORD_MIN_LENGTH = 6
PASSWORD_MAX_LENGTH = 256

EMAIL = Annotated[
    str,
    BeforeValidator(strip_whitespace),
    Field(
        min_length=2,
        max_length=EMAIL_MAX_LENGTH,
    )
]

REGISTRATION_EMAIL = Annotated[
    EMAIL,
    AfterValidator(validate_registration_email),
    Field(json_schema_extra={'format': 'email'}),
]

NAME = Annotated[
    str,
    BeforeValidator(strip_whitespace),
    Field(
        min_length=2,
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
