import pytest
from httpx import AsyncClient

class TestLessonAPI:
    NOT_EXISTING_LESSON_ID = 999

    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    def lessons_path(self, course_id: int) -> str:
        return f'/api/v1/courses/{course_id}/lessons'

    @pytest.mark.asyncio
    async def test_create_lesson_valid(self, client: AsyncClient):
        data = {
            'title': 'Test Lesson',
            'position': 1
        }
        response = await client.post(self.lessons_path(self.EXIST_COURSE_ID), json=data)

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    async def test_create_lesson_by_admin(self, admin_client: AsyncClient):
        data = {
            'title': 'Test Lesson',
            'position': 1
        }
        response = await admin_client.post(self.lessons_path(self.EXIST_COURSE_ID), json=data)

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    async def test_create_lesson_has_no_access_to_course(self, client: AsyncClient):
        data = {
            'title': 'Test Lesson',
            'position': 1
        }
        response = await client.post(self.lessons_path(2), json=data)

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_create_multiple_lessons_with_different_positions(self, client: AsyncClient):
        data = [
            {
                'title': 'Test Lesson',
                'position': i
            }
            for i in range(3)
        ]

        for i in range(3):
            response = await client.post(self.lessons_path(self.EXIST_COURSE_ID), json=data[i])
            assert response.status_code == 201

    @pytest.mark.asyncio
    @pytest.mark.filterwarnings('ignore')
    async def test_create_lessons_with_same_position(self, client: AsyncClient):
        data = {
            'title': 'Test Lesson',
            'position': 1
        }
        await client.post(self.lessons_path(self.EXIST_COURSE_ID), json=data)
        response = await client.post(self.lessons_path(self.EXIST_COURSE_ID), json=data)

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_get_full_lesson_valid(self, client: AsyncClient, create_lesson, create_lesson_content):
        lesson = create_lesson
        await create_lesson_content(lesson)

        response = await client.get(
            f'{self.lessons_path(lesson.course_id)}/{lesson.id}'
        )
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
        response = await client.get(
            f'{self.lessons_path(self.EXIST_COURSE_ID)}/{self.NOT_EXISTING_LESSON_ID}'
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_owner_can_edit_lesson_without_completing_previous_lessons(
            self, client: AsyncClient, create_lessons, create_lesson_content,
    ):
        lesson = (await create_lessons(2))[-1]
        content = await create_lesson_content(lesson)
        path = f'{self.lessons_path(lesson.course_id)}/{lesson.id}'

        response = await client.get(path)
        assert response.status_code == 200
        assert response.json()['contents'][0]['id'] == content.id
        assert (await client.post(f'{path}/completed')).status_code == 403

        title = {'title': 'Новое название'}
        response = await client.patch(path, json=title)
        assert response.status_code == 200
        assert response.json() == title
        assert (await client.get(path)).json()['title'] == title['title']

    @pytest.mark.asyncio
    async def test_admin_can_read_lesson_but_cannot_complete_without_enrollment(
            self, admin_client: AsyncClient, create_lesson, producer_mock,
    ):
        path = f'{self.lessons_path(create_lesson.course_id)}/{create_lesson.id}'
        assert (await admin_client.get(path)).status_code == 200
        assert (await admin_client.post(f'{path}/completed')).status_code == 403
        producer_mock.publish.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_non_owner_cannot_read_or_update_lesson_for_edit(
            self, second_client: AsyncClient, create_lesson,
    ):
        path = f'{self.lessons_path(create_lesson.course_id)}/{create_lesson.id}'
        assert (await second_client.get(path)).status_code == 403
        assert (await second_client.patch(path, json={'title': 'Новое название'})).status_code == 403

    @pytest.mark.asyncio
    async def test_patch_lesson_rejects_another_course(self, admin_client, create_lesson):
        lesson = create_lesson
        data = {'title': 'Новое название'}
        wrong_path = f'{self.lessons_path(self.NOT_EXISTING_COURSE_ID)}/{lesson.id}'
        assert (await admin_client.patch(wrong_path, json=data)).status_code == 404

        path = f'{self.lessons_path(lesson.course_id)}/{lesson.id}'
        response = await admin_client.patch(path, json=data)
        assert response.status_code == 200
        assert response.json() == data

    @pytest.mark.asyncio
    async def test_delete_lesson_valid(self, client: AsyncClient, create_lesson):
        lesson = create_lesson
        response = await client.delete(
            f'{self.lessons_path(lesson.course_id)}/{lesson.id}'
        )

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_lesson_by_admin(self, admin_client: AsyncClient, create_lesson):
        lesson = create_lesson
        response = await admin_client.delete(
            f'{self.lessons_path(lesson.course_id)}/{lesson.id}'
        )

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_lesson_has_no_access_to_course(self, second_client: AsyncClient, create_lesson):
        lesson = create_lesson
        response = await second_client.delete(
            f'{self.lessons_path(lesson.course_id)}/{lesson.id}'
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_delete_not_existing_lesson(self, client: AsyncClient):
        response = await client.delete(
            f'{self.lessons_path(self.EXIST_COURSE_ID)}/{self.NOT_EXISTING_LESSON_ID}'
        )

        assert response.status_code == 404


    @pytest.mark.asyncio
    async def test_complete_lesson_uses_course_from_path(self, client, create_lesson, producer_mock):
        lesson = create_lesson
        wrong_path = f'{self.lessons_path(self.NOT_EXISTING_COURSE_ID)}/{lesson.id}/completed'
        response = await client.post(wrong_path, params={'course_id': lesson.course_id})
        assert response.status_code == 404
        producer_mock.publish.assert_not_awaited()

        path = f'{self.lessons_path(lesson.course_id)}/{lesson.id}/completed'
        response = await client.post(path)
        assert response.status_code == 201
        producer_mock.publish.assert_awaited_once_with(
            'lesson.completed', message={'user_id': 1, 'course_id': lesson.course_id}
        )
