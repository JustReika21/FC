import pytest
from httpx import AsyncClient

from course.repositories.course_repository import COURSE_PER_PAGE


class TestAPI:
    API_PATH = 'api/v1/courses'
    NOT_EXISTING_COURSE_ID = 999

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ('title', 'description'), [
            ('test', 'test'),
            ('test', None),
            ('a' * 64, 'b' * 4096)
        ]
    )
    async def test_create_course_valid(
            self, client: AsyncClient, title: str, description: str
    ):
        response = await client.post(self.API_PATH, json={
            'title': title,
            'description': description,
        })

        assert response.status_code == 201

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ('title', 'description'), [
            ('a', 'test'),
            (None, 'test'),
            ('a' * 65, 'test'),
            ('test', 'a' * 4097)
        ]
    )
    async def test_create_course_invalid(
            self, client: AsyncClient, title: str, description: str
    ):
        response = await client.post(self.API_PATH, json={
            'title': title,
            'description': description,
        })

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_course_exist(self, client: AsyncClient, create_course):
        course = await create_course(title='test', description='test', author_id=1)
        response = await client.get(f'{self.API_PATH}/{course.id}')

        assert response.status_code == 200

        data = response.json()
        assert data['title'] == course.title
        assert data['description'] == course.description
        assert data['author_id'] == course.author_id

    @pytest.mark.asyncio
    async def test_get_course_not_exist(self, client: AsyncClient):
        response = await client.get(f'{self.API_PATH}/999')

        assert response.status_code == 404

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ('total', 'page', 'expected_courses', 'expected_pages'), [
            (0, 1, 0, 0),
            (1, 1, 1, 1),
            (COURSE_PER_PAGE, 1, COURSE_PER_PAGE, 1),
            (COURSE_PER_PAGE, 2, 0, 1),
            (COURSE_PER_PAGE + 1, 2, 1, 2),
        ]
    )
    async def test_get_courses(
            self, client: AsyncClient, create_course, total, page,
            expected_courses, expected_pages
    ):
        [await create_course() for _ in range(total)]
        response = await client.get(self.API_PATH, params={'page': page})

        assert response.status_code == 200

        data = response.json()
        assert len(data['courses']) == expected_courses
        assert data['total'] == total
        assert data['page'] == page
        assert data['pages'] == expected_pages

    @pytest.mark.asyncio
    async def test_get_courses_returns_different_courses_on_pages(
            self, client: AsyncClient, create_course
    ):
        [await create_course() for _ in range(COURSE_PER_PAGE + 1)]
        response_page_1 = await client.get(self.API_PATH, params={'page': 1})
        response_page_2 = await client.get(self.API_PATH, params={'page': 2})

        assert response_page_1.status_code == 200
        assert response_page_2.status_code == 200

        data_page_1 = response_page_1.json()
        data_page_2 = response_page_2.json()
        assert data_page_1['courses'][0] != data_page_2['courses'][0]

    @pytest.mark.asyncio
    async def test_get_courses_without_page(self, client: AsyncClient, create_course):
        await create_course()
        response = await client.get(self.API_PATH)

        assert response.status_code == 200

        data = response.json()
        assert len(data['courses']) == 1

    @pytest.mark.asyncio
    async def test_is_course_exist_success(self, client: AsyncClient, create_course):
        course = await create_course()
        response = await client.get(f'{self.API_PATH}/{course.id}/exist')
        assert response.status_code == 200
        assert response.json() is True

    @pytest.mark.asyncio
    async def test_is_course_exist_not_valid(self, client: AsyncClient, create_course):
        response = await client.get(f'{self.API_PATH}/{self.NOT_EXISTING_COURSE_ID}/exist')
        assert response.status_code == 200
        assert response.json() is False

    @pytest.mark.asyncio
    async def test_is_course_owner_returns_true(self, client: AsyncClient, create_course):
        course = await create_course(author_id=1)
        response = await client.get(
            f'{self.API_PATH}/{course.id}/is_owner',
            params={'user_id': 1}
        )
        assert response.status_code == 200
        assert response.json() is True

    @pytest.mark.asyncio
    async def test_is_course_owner_returns_false(self, client: AsyncClient, create_course):
        course = await create_course(author_id=999)
        response = await client.get(
            f'{self.API_PATH}/{course.id}/is_owner',
            params={'user_id': 1}
        )
        assert response.status_code == 200
        assert response.json() is False

    @pytest.mark.asyncio
    async def test_delete_course_exist(self, client: AsyncClient, create_course):
        course = await create_course()
        response = await client.delete(f'{self.API_PATH}/{course.id}')

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_course_by_admin(self, admin_client: AsyncClient, create_course):
        course = await create_course()
        response = await admin_client.delete(f'{self.API_PATH}/{course.id}')

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_course_not_exist(self, client: AsyncClient):
        response = await client.delete(f'{self.API_PATH}/999')

        assert response.status_code == 404

    @pytest.mark.asyncio
    @pytest.mark.filterwarnings('ignore')
    async def test_delete_course_by_not_owner_invalid(self, client: AsyncClient,create_course):
        course = await create_course(author_id=999)
        response = await client.delete(f'{self.API_PATH}/{course.id}')

        assert response.status_code == 403
