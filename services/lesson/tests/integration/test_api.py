import pytest
from httpx import AsyncClient


class TestLessonAPI:
    API_PATH = '/api/v1/lessons'

    @pytest.mark.asyncio
    async def test_create_lesson_valid(self, client: AsyncClient):
        data = {
            'course_id': 1,
            'title': 'Test Lesson',
            'position': 1
        }
        response = await client.post(self.API_PATH, json=data)

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    async def test_create_lessons_valid(self, client: AsyncClient):
        data = [
            {
                'course_id': 1,
                'title': 'Test Lesson',
                'position': i
            }
            for i in range(3)
        ]

        for i in range(3):
            response = await client.post(self.API_PATH, json=data[i])
            assert response.status_code == 201

    @pytest.mark.asyncio
    @pytest.mark.parametrize('total, expected', [
        (0, 0),
        (1, 1),
        (5, 5),
    ])
    async def test_get_lessons(self, client: AsyncClient, create_lessons, total, expected):
        await create_lessons(total)
        response = await client.get(f'{self.API_PATH}/course/1')

        assert response.status_code == 200

        data = response.json()
        assert len(data) == expected

    @pytest.mark.asyncio
    async def test_create_lesson_content_valid(self, client: AsyncClient, create_lesson):
        lesson = create_lesson
        data = {
            'lesson_id': lesson.id,
            'content': 'Test Lesson',
            'type': 'TEXT',
            'position': 1
        }
        response = await client.post(f'{self.API_PATH}/{lesson.id}/content', json=data)

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    async def test_create_lesson_content_in_not_exist_lesson(self, client: AsyncClient):
        data = {
            'lesson_id': 999,
            'content': 'Test Lesson',
            'type': 'TEXT',
            'position': 1
        }
        response = await client.post(f'{self.API_PATH}/{999}/content', json=data)

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_create_lesson_contents_with_different_position(self, client: AsyncClient, create_lesson):
        lesson = create_lesson
        for i in range(2):
            data = {
                'lesson_id': lesson.id,
                'content': 'Test Lesson',
                'type': 'TEXT',
                'position': i
            }
            response = await client.post(f'{self.API_PATH}/{lesson.id}/content', json=data)

            assert response.status_code == 201

    @pytest.mark.asyncio
    async def test_create_lesson_contents_with_same_position(
            self, client: AsyncClient, create_lesson
    ):
        lesson = create_lesson
        for i in range(2):
            data = {
                'lesson_id': lesson.id,
                'content': 'Test Lesson',
                'type': 'TEXT',
                'position': 1
            }
            response = await client.post(
                f'{self.API_PATH}/{lesson.id}/content', json=data)

            assert response.status_code == 201

    @pytest.mark.asyncio
    async def test_get_full_lesson_valid(self, client: AsyncClient, create_lesson, create_lesson_content):
        lesson = create_lesson
        await create_lesson_content(lesson)

        response = await client.get(f'{self.API_PATH}/{lesson.id}')
        assert response.status_code == 200

        data = response.json()
        assert data['id'] == 1
        assert data['title'] == 'test'

        content = data['contents'][0]
        assert content['id'] == 1
        assert content['type'] == 'text'
        assert content['position'] == 1

    @pytest.mark.asyncio
    async def test_get_full_lesson_invalid(self, client: AsyncClient):
        response = await client.get(f'{self.API_PATH}/999')
        assert response.status_code == 404