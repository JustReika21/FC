import pytest
from httpx import ASGITransport, AsyncClient

from lesson.main import app

class TestLessonContentAPI:
    EXIST_LESSON_ID = 1
    NOT_EXISTING_LESSON_ID = 999

    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    EXIST_CONTENT_ID = 1
    NOT_EXISTING_CONTENT_ID = 999

    def get_api_path(self, course_id: int, lesson_id: int) -> str:
        return f'/api/v1/courses/{course_id}/lessons/{lesson_id}/contents'

    @pytest.mark.asyncio
    async def test_create_lesson_content_valid(self, client: AsyncClient, create_lesson):
        lesson = create_lesson
        data = {
            'content': 'Test Lesson',
            'type': 'TEXT',
            'position': 1
        }
        response = await client.post(f'{self.get_api_path(lesson.course_id, lesson.id)}', json=data)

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
        response = await admin_client.post(f'{self.get_api_path(lesson.course_id, lesson.id)}', json=data)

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
        response = await second_client.post(f'{self.get_api_path(lesson.course_id, lesson.id)}', json=data)

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_create_lesson_content_in_not_exist_lesson(self, client: AsyncClient):
        data = {
            'content': 'Test Lesson',
            'type': 'TEXT',
            'position': 1
        }
        response = await client.post(f'{self.get_api_path(self.EXIST_COURSE_ID, self.NOT_EXISTING_LESSON_ID)}', json=data)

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
            response = await client.post(f'{self.get_api_path(lesson.course_id, lesson.id)}', json=data)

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
            response = await client.post(f'{self.get_api_path(lesson.course_id, lesson.id)}', json=data)

            assert response.status_code == 201
            assert response.json()['id'] == i + 1

    @pytest.mark.asyncio
    async def test_delete_lesson_content_valid(self, client: AsyncClient, create_lesson, create_lesson_content):
        lesson = create_lesson
        content = await create_lesson_content(lesson)
        response = await client.delete(f'{self.get_api_path(lesson.course_id, lesson.id)}/{content.id}')

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_lesson_content_by_admin(self, admin_client: AsyncClient, create_lesson, create_lesson_content):
        lesson = create_lesson
        content = await create_lesson_content(lesson)
        response = await admin_client.delete(f'{self.get_api_path(lesson.course_id, lesson.id)}/{content.id}')

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_lesson_content_has_no_access_to_course(
            self, second_client: AsyncClient, create_lesson, create_lesson_content
    ):
        lesson = create_lesson
        content = await create_lesson_content(lesson)
        response = await second_client.delete(f'{self.get_api_path(lesson.course_id, lesson.id)}/{content.id}')

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_delete_lesson_content_not_exist_lesson(
            self, second_client: AsyncClient, create_lesson, create_lesson_content
    ):
        lesson = create_lesson
        content = await create_lesson_content(lesson)
        response = await second_client.delete(
            f'{self.get_api_path(self.EXIST_COURSE_ID, self.NOT_EXISTING_LESSON_ID)}/{content.id}'
        )

        assert response.status_code == 404
        
    @pytest.mark.asyncio
    async def test_delete_lesson_content_in_not_exist_lesson_content(
            self, client: AsyncClient, create_lesson
    ):
        lesson = create_lesson
        response = await client.delete(
            f'{self.get_api_path(lesson.course_id, lesson.id)}/{self.NOT_EXISTING_CONTENT_ID}'
        )

        assert response.status_code == 404


    @pytest.mark.asyncio
    async def test_patch_content_rejects_another_lesson(self, client, create_lessons, create_lesson_content):
        first, second = await create_lessons(2)
        content = await create_lesson_content(second)
        path = f'{self.get_api_path(first.course_id, first.id)}/{content.id}'

        response = await client.patch(path, json={'content': 'Изменённый текст'})
        assert response.status_code == 404

        path = f'{self.get_api_path(second.course_id, second.id)}/{content.id}'
        response = await client.patch(path, json={'content': 'Изменённый текст'})
        assert response.status_code == 200
        assert response.json()['content'] == 'Изменённый текст'

    @pytest.mark.asyncio
    async def test_content_writes_require_lesson_in_course(self, client, create_lessons, create_lesson_content):
        lesson = (await create_lessons(1, course_id=2))[0]
        content = await create_lesson_content(lesson)
        path = self.get_api_path(self.EXIST_COURSE_ID, lesson.id)

        assert (await client.post(path, json={'content': 'Текст', 'type': 'text'})).status_code == 404
        assert (await client.patch(f'{path}/{content.id}', json={'content': 'Текст'})).status_code == 404
        assert (await client.delete(f'{path}/{content.id}')).status_code == 404

    @pytest.mark.asyncio
    async def test_admin_content_access_checks_course_and_lesson(
            self, admin_client, create_lessons, create_lesson_content,
    ):
        first, second = await create_lessons(2)
        content = await create_lesson_content(first)

        path = self.get_api_path(first.course_id, first.id)
        response = await admin_client.get(f'{path}/{content.id}/has_access_to_content')
        assert response.status_code == 200
        assert response.json() is True
        missing_path = f'{path}/{self.NOT_EXISTING_CONTENT_ID}/has_access_to_content'
        assert (await admin_client.get(missing_path)).status_code == 404

        for course_id, lesson_id in ((first.course_id, second.id), (self.NOT_EXISTING_COURSE_ID, first.id)):
            path = self.get_api_path(course_id, lesson_id)
            assert (await admin_client.get(f'{path}/{content.id}/has_access_to_content')).status_code == 404

    @pytest.mark.asyncio
    async def test_content_access_requires_bearer_token(self):
        path = self.get_api_path(self.EXIST_COURSE_ID, self.EXIST_LESSON_ID)
        async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
            response = await client.get(f'{path}/{self.EXIST_CONTENT_ID}/has_access_to_content')
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_test_case_writes_require_lesson_in_course(self, client, create_lessons, create_lesson_content):
        lesson = (await create_lessons(1, course_id=2))[0]
        content = await create_lesson_content(lesson)
        path = f'{self.get_api_path(self.EXIST_COURSE_ID, lesson.id)}/{content.id}/test_cases'
        data = {'test_cases': [{'input': '1', 'output': '2'}]}

        assert (await client.post(path, json=data)).status_code == 404

    @pytest.mark.asyncio
    async def test_test_cases_validate_course_and_lesson(self, client, create_lessons, create_lesson_content):
        first, second = await create_lessons(2)
        completion = await client.post(f'/api/v1/courses/{first.course_id}/lessons/{first.id}/completed')
        assert completion.status_code == 201

        content = await create_lesson_content(first)
        path = f'{self.get_api_path(first.course_id, first.id)}/{content.id}/test_cases'
        data = {'test_cases': [{'input': '1', 'output': '2'}]}
        response = await client.post(path, json=data)
        assert response.status_code == 201

        for suffix in ('', '/all', '/preview'):
            valid = await client.get(f'{path}{suffix}')
            assert valid.status_code == 200
            assert valid.json()['test_cases'][0]['output'] == '2'

            for course_id, lesson_id in ((first.course_id, second.id), (self.NOT_EXISTING_COURSE_ID, first.id)):
                wrong = f'{self.get_api_path(course_id, lesson_id)}/{content.id}/test_cases{suffix}'
                assert (await client.get(wrong)).status_code == 404

        page = await client.get(path, params={'page': 2})
        assert page.status_code == 200
        assert page.json() == {'test_cases': [], 'page': 2, 'pages': 1, 'limit': 50, 'total': 1}
        assert (await client.get(path, params={'page': 0})).status_code == 422

        runner_suffix = f'/contents/{content.id}/test_cases/all'
        runner_path = f'/api/v1/lessons/{first.id}{runner_suffix}'
        response = await client.get(runner_path)
        assert response.status_code == 200
        assert response.json()['test_cases'][0]['output'] == '2'

        assert (await client.get(f'/api/v1/lessons/{second.id}{runner_suffix}')).status_code == 404

        case_id = valid.json()['test_cases'][0]['id']
        case_path = f'{path}/{case_id}'
        wrong_course = self.get_api_path(self.NOT_EXISTING_COURSE_ID, first.id)
        wrong_case_path = f'{wrong_course}/{content.id}/test_cases/{case_id}'
        assert (await client.patch(wrong_case_path, json={'output': '3'})).status_code == 404
        assert (await client.delete(wrong_case_path)).status_code == 404

        updated = await client.patch(case_path, json={'output': '3'})
        assert updated.status_code == 200
        assert updated.json()['output'] == '3'
        assert (await client.delete(case_path)).status_code == 204
        assert (await client.get(f'{path}/preview')).json() == {'test_cases': []}
