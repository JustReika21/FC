from lesson.database.models import ContentType


def strip_whitespace(v: str) -> str:
    if not isinstance(v, str):
        raise TypeError('Expected a string')
    return v.strip()


def normalize_content_type(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError(
            f'Неизвестный тип контента: {value}.'
        )

    try:
        ContentType(value.lower())
    except ValueError:
        raise ValueError(
            f'Неизвестный тип контента: {value}.'
        )

    return value.upper()
