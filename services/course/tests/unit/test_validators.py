import pytest
from pydantic import ValidationError

from course.schemas.schemas import CourseBase
from course.schemas.validators import Title, Description


class TitleTestSchema(CourseBase):
    title: Title


class DescriptionTestSchema(CourseBase):
    description: Description


class TestTitleValidator:
    @pytest.mark.parametrize(
        ('title', 'expected'), [
            ('a' * 64, 'a' * 64),
            ('    Course Title    ', 'Course Title'),
            ('CT', 'CT'),
            ('12345', '12345'),
            ('Название курса', 'Название курса')
        ]
    )
    def test_title_validator_valid(self, title, expected):
        result = TitleTestSchema(title=title)

        assert result.title == expected

    @pytest.mark.parametrize(
        'title',
        ['a', '  a  ', 'a' * 128, None]
    )
    def test_title_validator_invalid(self, title):
        with pytest.raises(ValidationError):
            TitleTestSchema(title=title)


class TestDescriptionValidator:
    @pytest.mark.parametrize(
        ('description', 'expected'), [
            (None, None),
            ('     ', None),
            ('a    ', 'a'),
            ('a' * 4096, 'a' * 4096),
            ('Описание курса', 'Описание курса')
        ]
    )
    def test_description_validator_valid(self, description, expected):
        result = DescriptionTestSchema(description=description)

        assert result.description == expected

    @pytest.mark.parametrize(
        'description',
        ['a' * 4097]
    )
    def test_description_validator_invalid(self, description):
        with pytest.raises(ValidationError):
            DescriptionTestSchema(description=description)
