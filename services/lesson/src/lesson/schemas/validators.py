from typing import Annotated

from pydantic import BeforeValidator

from lesson.schemas.utils import normalize_content_type

ContentTypeValidator = Annotated[
    str,
    BeforeValidator(normalize_content_type)
]