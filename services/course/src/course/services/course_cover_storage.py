from base64 import b64encode
from functools import cache
from mimetypes import guess_file_type
from pathlib import Path
from uuid import uuid4

from course.exc.exceptions import CourseCoverStorageError
from course.settings import DEFAULT_COURSE_COVER, settings

DEFAULT_COURSE_COVER_PATH = Path(__file__).resolve().parents[1] / 'assets' / DEFAULT_COURSE_COVER


@cache
def _read_default_cover() -> str:
    data = b64encode(DEFAULT_COURSE_COVER_PATH.read_bytes()).decode('ascii')
    return f'data:image/jpeg;base64,{data}'


def read_course_cover(filename: str | None) -> str:
    try:
        if filename and filename != DEFAULT_COURSE_COVER:
            try:
                data = (settings.COURSE_COVER_DIR / filename).read_bytes()
                media_type, _ = guess_file_type(filename)
                return f'data:{media_type};base64,{b64encode(data).decode("ascii")}'
            except FileNotFoundError:
                raise CourseCoverStorageError('Файл не найден')

        return _read_default_cover()
    except OSError as exc:
        raise CourseCoverStorageError('Не удалось прочитать обложку курса') from exc


def save_course_cover(data: bytes, extension: str) -> str:
    try:
        settings.COURSE_COVER_DIR.mkdir(parents=True, exist_ok=True)
        while True:
            filename = f'{uuid4().hex}{extension}'
            path = settings.COURSE_COVER_DIR / filename
            try:
                file = path.open('xb')
            except FileExistsError:
                continue

            try:
                with file:
                    file.write(data)
            except OSError:
                delete_course_cover(filename)
                raise

            return filename
    except OSError as exc:
        raise CourseCoverStorageError('Не удалось сохранить обложку курса') from exc


def delete_course_cover(filename: str) -> None:
    if filename == DEFAULT_COURSE_COVER:
        return

    try:
        (settings.COURSE_COVER_DIR / filename).unlink(missing_ok=True)
    except OSError:
        raise CourseCoverStorageError('Не удалось удалить файл обложки %s', filename)
