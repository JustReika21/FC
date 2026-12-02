from base64 import b64decode
from io import BytesIO

import pytest
from PIL import Image

from course.dependencies import get_current_user
from course.main import app
from course.schemas.cover import MAX_COURSE_COVER_SIZE
from course.services.course_cover_storage import DEFAULT_COURSE_COVER_PATH
from course.settings import settings


@pytest.fixture
def cover_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'COURSE_COVER_DIR', tmp_path)
    return tmp_path


def make_cover(image_format: str) -> bytes:
    data = BytesIO()
    Image.new('RGB', (20, 20)).save(data, format=image_format)
    return data.getvalue()


async def get_catalog_cover(client, course_id: int) -> tuple[str, bytes]:
    response = await client.get('/api/v1/courses')
    assert response.status_code == 200
    course = next(course for course in response.json()['courses'] if course['id'] == course_id)
    media_type, encoded = course['cover'].split(',', 1)
    return media_type, b64decode(encoded, validate=True)


@pytest.mark.asyncio
async def test_create_course_with_cover(client, cover_dir):
    png = make_cover('PNG')
    response = await client.post(
        '/api/v1/courses',
        data={'title': 'Курс'},
        files={'cover': ('cover.png', png, 'image/png')},
    )

    assert response.status_code == 201
    saved_file, = cover_dir.iterdir()
    assert saved_file.read_bytes() == png

    course_id = response.json()['id']
    assert await get_catalog_cover(client, course_id) == ('data:image/png;base64', png)

    saved_file.unlink()
    assert await get_catalog_cover(client, course_id) == (
        'data:image/jpeg;base64', DEFAULT_COURSE_COVER_PATH.read_bytes(),
    )


@pytest.mark.asyncio
async def test_create_course_with_invalid_cover_leaves_no_course_or_file(client, cover_dir):
    response = await client.post(
        '/api/v1/courses',
        data={'title': 'Курс', 'description': 'Описание'},
        files={'cover': ('cover.png', b'bad', 'image/png')},
    )

    assert response.status_code == 422
    assert list(cover_dir.iterdir()) == []
    assert (await client.get('/api/v1/courses')).json()['courses'] == []


@pytest.mark.asyncio
async def test_course_cover_lifecycle(client, cover_dir):
    response = await client.post('/api/v1/courses', json={'title': 'Курс', 'description': None})
    assert response.status_code == 201
    course_id = response.json()['id']
    course_url = f'/api/v1/courses/{course_id}'
    default_cover = await get_catalog_cover(client, course_id)

    assert default_cover == ('data:image/jpeg;base64', DEFAULT_COURSE_COVER_PATH.read_bytes())
    assert list(cover_dir.iterdir()) == []

    png = make_cover('PNG')
    response = await client.patch(course_url, files={'cover': ('../cover.jpg', png, 'image/jpeg')})
    assert response.status_code == 200
    first_file, = cover_dir.iterdir()
    assert first_file.suffix == '.png'
    assert first_file.read_bytes() == png
    assert await get_catalog_cover(client, course_id) == ('data:image/png;base64', png)

    assert (await client.patch(course_url, json={'title': 'Новое название'})).status_code == 200
    assert list(cover_dir.iterdir()) == [first_file]

    response = await client.patch(course_url, files={'cover': ('cover.png', png, 'image/png')})
    assert response.status_code == 200
    second_file, = cover_dir.iterdir()
    assert second_file != first_file
    assert second_file.read_bytes() == png

    assert (await client.patch(course_url, json={'cover': None})).status_code == 200
    assert (await client.patch(course_url, json={'cover': None})).status_code == 200
    assert list(cover_dir.iterdir()) == []
    assert await get_catalog_cover(client, course_id) == default_cover

    response = await client.patch(course_url, files={'cover': ('cover.png', png, 'image/png')})
    assert response.status_code == 200
    assert (await client.delete(course_url)).status_code == 204
    assert list(cover_dir.iterdir()) == []
    assert (await client.get('/api/v1/courses')).json()['courses'] == []


@pytest.mark.asyncio
async def test_rejected_course_cover_keeps_existing_file(client, create_course, cover_dir):
    course = await create_course()
    url = f'/api/v1/courses/{course.id}'
    original = make_cover('JPEG')
    response = await client.patch(url, files={'cover': ('cover.jpg', original, 'image/jpeg')})
    assert response.status_code == 200
    saved_file, = cover_dir.iterdir()

    response = await client.patch(url, files={'cover': ('cover.png', b'bad', 'image/png')})
    assert response.status_code == 422

    oversized = b'0' * (MAX_COURSE_COVER_SIZE + 1)
    response = await client.patch(url, files={'cover': ('cover.png', oversized, 'image/png')})
    assert response.status_code == 413
    assert list(cover_dir.iterdir()) == [saved_file]
    assert await get_catalog_cover(client, course.id) == ('data:image/jpeg;base64', original)


@pytest.mark.asyncio
async def test_course_cover_can_only_be_changed_by_owner_or_admin(client, create_course, cover_dir):
    course = await create_course(author_id=999)
    url = f'/api/v1/courses/{course.id}'
    png = make_cover('PNG')

    response = await client.patch(url, files={'cover': ('cover.png', png, 'image/png')})
    assert response.status_code == 403
    assert list(cover_dir.iterdir()) == []


@pytest.mark.asyncio
async def test_admin_can_change_and_reset_course_cover(admin_client, create_course, cover_dir):
    course = await create_course(author_id=999)
    url = f'/api/v1/courses/{course.id}'
    png = make_cover('PNG')

    response = await admin_client.patch(url, files={'cover': ('cover.png', png, 'image/png')})
    assert response.status_code == 200
    assert (await admin_client.patch(url, json={'cover': None})).status_code == 200
    assert list(cover_dir.iterdir()) == []


@pytest.mark.asyncio
async def test_patch_requires_jwt(client, create_course, monkeypatch):
    course = await create_course()
    monkeypatch.delitem(app.dependency_overrides, get_current_user)

    response = await client.patch(f'/api/v1/courses/{course.id}', json={'cover': None})
    assert response.status_code == 401
