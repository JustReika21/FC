from io import BytesIO

from PIL import Image
from pydantic import BaseModel, PrivateAttr, model_validator

from course.exc.exceptions import CourseCoverTooLargeError, InvalidCourseCoverError


MAX_COURSE_COVER_SIZE = 2 * 1024 * 1024
MAX_COURSE_COVER_PIXELS = 16_000_000
COVER_EXTENSIONS = {'JPEG': '.jpg', 'PNG': '.png'}


def validate_course_cover(data: bytes) -> str:
    if len(data) > MAX_COURSE_COVER_SIZE:
        raise CourseCoverTooLargeError('Размер обложки не должен превышать 2 МиБ')

    try:
        with Image.open(BytesIO(data), formats=list(COVER_EXTENSIONS)) as image:
            extension = COVER_EXTENSIONS[image.format]
            if image.width * image.height > MAX_COURSE_COVER_PIXELS:
                raise InvalidCourseCoverError('Обложка не должна превышать 16 миллионов пикселей')
            image.verify()
        with Image.open(BytesIO(data), formats=list(COVER_EXTENSIONS)) as image:
            image.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise InvalidCourseCoverError('Загрузите корректное изображение JPEG или PNG') from exc

    return extension


class CourseCoverUpload(BaseModel):
    data: bytes
    _extension: str = PrivateAttr()

    @model_validator(mode='after')
    def validate_image(self):
        self._extension = validate_course_cover(self.data)
        return self

    @property
    def extension(self) -> str:
        return self._extension
