from io import BytesIO

import pytest
from PIL import Image

from course.exc.exceptions import InvalidCourseCoverError, CourseCoverTooLargeError
from course.schemas.cover import MAX_COURSE_COVER_SIZE, validate_course_cover


@pytest.mark.parametrize(('image_format', 'expected_extension'), [
    ('JPEG', '.jpg'),
    ('PNG', '.png'),
])
def test_validate_course_cover_returns_extension(image_format, expected_extension):
    data = BytesIO()
    Image.new('RGB', (20, 20)).save(data, format=image_format)

    assert validate_course_cover(data.getvalue()) == expected_extension


@pytest.mark.parametrize('data', [b'', b'<svg></svg>', b'\xff\xd8\xff'])
def test_validate_course_cover_rejects_invalid_data(data):
    with pytest.raises(InvalidCourseCoverError):
        validate_course_cover(data)


def test_validate_course_cover_rejects_truncated_jpeg():
    data = BytesIO()
    Image.new('RGB', (20, 20)).save(data, format='JPEG')

    with pytest.raises(InvalidCourseCoverError):
        validate_course_cover(data.getvalue()[:-2])


def test_validate_course_cover_rejects_unsupported_format():
    data = BytesIO()
    Image.new('RGB', (20, 20)).save(data, format='GIF')

    with pytest.raises(InvalidCourseCoverError):
        validate_course_cover(data.getvalue())


def test_validate_course_cover_rejects_oversized_data():
    with pytest.raises(CourseCoverTooLargeError):
        validate_course_cover(b'0' * (MAX_COURSE_COVER_SIZE + 1))
