from email_validator import EmailNotValidError, validate_email


def strip_whitespace(v: str) -> str:
    if not isinstance(v, str):
        raise TypeError('Expected a string')
    return v.strip()


def validate_registration_email(value: str) -> str:
    try:
        validate_email(value, check_deliverability=False)
    except EmailNotValidError:
        raise ValueError('Некорректный адрес электронной почты') from None
    return value