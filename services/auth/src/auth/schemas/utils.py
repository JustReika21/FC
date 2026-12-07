from email_validator import EmailNotValidError, validate_email
from pydantic_core import PydanticCustomError


def strip_whitespace(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


def validate_registration_email(value: str) -> str:
    try:
        validate_email(value, check_deliverability=False)
    except EmailNotValidError:
        raise PydanticCustomError('invalid_email', 'Некорректный адрес электронной почты') from None
    return value
