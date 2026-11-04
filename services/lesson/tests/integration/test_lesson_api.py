import pytest
from httpx import AsyncClient

class TestLessonAPI:
    API_PATH = '/api/v1/lessons'

    EXIST_LESSON_ID = 1
    NOT_EXISTING_LESSON_ID = 999

    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    @pytest.mark.asyncio
    async def test_create_lesson_valid(self, client: AsyncClient):
        data = {
            'course_id': self.EXIST_COURSE_ID,
            'title': 'Test Lesson',
            'position': 1
        }
        response = await client.post(self.API_PATH, json=data)

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    async def test_create_lesson_by_admin(self, admin_client: AsyncClient):
        data = {
            'course_id': self.EXIST_COURSE_ID,
            'title': 'Test Lesson',
            'position': 1
        }
        response = await admin_client.post(self.API_PATH, json=data)

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    async def test_create_lesson_has_no_access_to_course(self, client: AsyncClient):
        data = {
            'course_id': 2,
            'title': 'Test Lesson',
            'position': 1
        }
        response = await client.post(self.API_PATH, json=data)

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_create_multiple_lessons_with_different_positions(self, client: AsyncClient):
        data = [
            {
                'course_id': self.EXIST_COURSE_ID,
                'title': 'Test Lesson',
                'position': i
            }
            for i in range(3)
        ]

        for i in range(3):
            response = await client.post(self.API_PATH, json=data[i])
            assert response.status_code == 201

    @pytest.mark.asyncio
    @pytest.mark.filterwarnings('ignore')
    async def test_create_lessons_with_same_position(self, client: AsyncClient):
        data = {
            'course_id': self.EXIST_COURSE_ID,
            'title': 'Test Lesson',
            'position': 1
        }
        await client.post(self.API_PATH, json=data)
        response = await client.post(self.API_PATH, json=data)

        assert response.status_code == 400

    @pytest.mark.asyncio
    @pytest.mark.parametrize('total, expected', [
        (0, 0),
        (1, 1),
        (5, 5),
    ])
    async def test_get_lessons_valid(self, client: AsyncClient, create_lessons, total, expected):
        await create_lessons(total)
        response = await client.get(f'{self.API_PATH}/course/{self.EXIST_COURSE_ID}')

        assert response.status_code == 200

        data = response.json()
        assert len(data) == expected
        
    @pytest.mark.asyncio
    async def test_get_lessons_in_not_existing_course_id(self, client: AsyncClient):
        response = await client.get(f'{self.API_PATH}/course/{self.NOT_EXISTING_COURSE_ID}')
        assert response.status_code == 200
        assert response.json() == []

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
    async def test_get_full_not_existing_lesson(self, client: AsyncClient):
        response = await client.get(f'{self.API_PATH}/{self.NOT_EXISTING_LESSON_ID}')
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_lesson_valid(self, client: AsyncClient, create_lesson):
        lesson = create_lesson
        response = await client.delete(
            f'{self.API_PATH}/{lesson.id}', params={'course_id': lesson.course_id}
        )

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_lesson_by_admin(self, admin_client: AsyncClient, create_lesson):
        lesson = create_lesson
        response = await admin_client.delete(
            f'{self.API_PATH}/{lesson.id}', params={'course_id': lesson.course_id}
        )

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_lesson_has_no_access_to_course(self, second_client: AsyncClient, create_lesson):
        lesson = create_lesson
        response = await second_client.delete(
            f'{self.API_PATH}/{lesson.id}', params={'course_id': lesson.course_id}
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_delete_not_existing_lesson(self, client: AsyncClient):
        response = await client.delete(
            f'{self.API_PATH}/{self.NOT_EXISTING_LESSON_ID}',
            params={'course_id': self.EXIST_COURSE_ID}
        )

        assert response.status_code == 404
