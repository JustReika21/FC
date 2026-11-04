import pytest
from course.schemas.utils import strip_whitespace


class TestUtils:
    @pytest.mark.parametrize(
        ('value', 'expected'), [
            (None, None),
            ('', None),
            ('    ', None),
            ('   String   ', 'String'),
        ]
    )
    def test_strip_whitespace_valid(self, value, expected):
        assert strip_whitespace(value) == expected