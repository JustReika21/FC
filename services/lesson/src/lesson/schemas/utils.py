from lesson.database.models import ContentType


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
