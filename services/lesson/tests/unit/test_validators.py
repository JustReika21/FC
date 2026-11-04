import pytest
from pydantic import ValidationError

from lesson.schemas.schemas import LessonBase
from lesson.schemas.validators import ContentTypeValidator


class ContentTypeTestSchema(LessonBase):
    type: ContentTypeValidator


class TestValidators:
    @pytest.mark.parametrize('type', [
        'text', 'python', 'TEXT', 'JAVA', 'Java'
    ])
    def test_content_type_validator_valid(self, type: str):
        result = ContentTypeTestSchema(type=type)

        assert result.type == type.upper()

    @pytest.mark.parametrize('type', [
        'txt', '  Python   ', '123', None
    ])
    def test_content_type_validator_invalid(self, type: str):
        with pytest.raises(ValidationError):
            ContentTypeTestSchema(type=type)
