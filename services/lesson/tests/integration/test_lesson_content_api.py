import pytest
from httpx import AsyncClient

class TestLessonContentAPI:
    EXIST_LESSON_ID = 1
    NOT_EXISTING_LESSON_ID = 999

    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    EXIST_CONTENT_ID = 1
    NOT_EXISTING_CONTENT_ID = 999

    def get_api_path(self, lesson_id: int) -> str:
        return f'/api/v1/lessons/{lesson_id}/contents'

    @pytest.mark.asyncio
    async def test_create_lesson_content_valid(self, client: AsyncClient, create_lesson):
        lesson = create_lesson
        data = {
            'content': 'Test Lesson',
            'type': 'TEXT',
            'position': 1
        }
        response = await client.post(f'{self.get_api_path(lesson.id)}', json=data)

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    async def test_create_lesson_content_by_admin(self, admin_client: AsyncClient, create_lesson):
        lesson = create_lesson
        data = {
            'content': 'Test Lesson',
            'type': 'TEXT',
            'position': 1
        }
        response = await admin_client.post(f'{self.get_api_path(lesson.id)}', json=data)

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    async def test_create_lesson_content_has_no_access_to_course(
            self, second_client: AsyncClient, create_lesson
    ):
        lesson = create_lesson
        data = {
            'content': 'Test Lesson',
            'type': 'TEXT',
            'position': 1
        }
        response = await second_client.post(f'{self.get_api_path(lesson.id)}', json=data)

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_create_lesson_content_in_not_exist_lesson(self, client: AsyncClient):
        data = {
            'content': 'Test Lesson',
            'type': 'TEXT',
            'position': 1
        }
        response = await client.post(f'{self.get_api_path(self.NOT_EXISTING_LESSON_ID)}', json=data)

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_create_multiple_lesson_contents_with_different_position(
            self, client: AsyncClient, create_lesson
    ):
        lesson = create_lesson
        for i in range(3):
            data = {
                'content': 'Test Lesson',
                'type': 'TEXT',
                'position': i
            }
            response = await client.post(f'{self.get_api_path(lesson.id)}', json=data)

            assert response.status_code == 201
            assert response.json()['id'] == i + 1

    @pytest.mark.asyncio
    async def test_create_lesson_contents_with_same_position(self, client: AsyncClient, create_lesson):
        lesson = create_lesson
        for i in range(2):
            data = {
                'content': 'Test Lesson',
                'type': 'TEXT',
                'position': 1
            }
            response = await client.post(f'{self.get_api_path(lesson.id)}', json=data)

            assert response.status_code == 201
            assert response.json()['id'] == i + 1

    @pytest.mark.asyncio
    async def test_delete_lesson_content_valid(self, client: AsyncClient, create_lesson, create_lesson_content):
        lesson = create_lesson
        content = await create_lesson_content(lesson)
        response = await client.delete(f'{self.get_api_path(lesson.id)}/{content.id}')

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_lesson_content_by_admin(self, admin_client: AsyncClient, create_lesson, create_lesson_content):
        lesson = create_lesson
        content = await create_lesson_content(lesson)
        response = await admin_client.delete(f'{self.get_api_path(lesson.id)}/{content.id}')

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_lesson_content_has_no_access_to_course(
            self, second_client: AsyncClient, create_lesson, create_lesson_content
    ):
        lesson = create_lesson
        content = await create_lesson_content(lesson)
        response = await second_client.delete(f'{self.get_api_path(lesson.id)}/{content.id}')

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_delete_lesson_content_not_exist_lesson(
            self, second_client: AsyncClient, create_lesson, create_lesson_content
    ):
        lesson = create_lesson
        content = await create_lesson_content(lesson)
        response = await second_client.delete(
            f'{self.get_api_path(self.NOT_EXISTING_LESSON_ID)}/{content.id}'
        )

        assert response.status_code == 404
        
    @pytest.mark.asyncio
    async def test_delete_lesson_content_in_not_exist_lesson_content(
            self, client: AsyncClient, create_lesson
    ):
        lesson = create_lesson
        response = await client.delete(
            f'{self.get_api_path(lesson.id)}/{self.NOT_EXISTING_CONTENT_ID}'
        )

        assert response.status_code == 404
