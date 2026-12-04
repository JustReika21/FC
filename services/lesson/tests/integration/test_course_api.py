import pytest
from httpx import AsyncClient


class TestCourseAPI:
    API_PATH = '/api/v1/courses'

    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999
    @pytest.mark.asyncio
    @pytest.mark.parametrize('total, expected', [
        (0, 0),
        (1, 1),
        (5, 5),
    ])
    async def test_get_lessons_valid(self, client: AsyncClient, create_lessons, total, expected):
        await create_lessons(total)
        response = await client.get(f'{self.API_PATH}/{self.EXIST_COURSE_ID}/lessons')

        assert response.status_code == 200

        data = response.json()
        assert len(data) == expected

    @pytest.mark.asyncio
    async def test_get_lessons_in_not_existing_course_id(self, client: AsyncClient):
        response = await client.get(f'{self.API_PATH}/{self.NOT_EXISTING_COURSE_ID}/lessons')
        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    async def test_get_total_lessons_in_existing_course(self, client: AsyncClient, create_lessons):
        await create_lessons(3)
        response = await client.get(f'{self.API_PATH}/{self.EXIST_COURSE_ID}/total_lessons')

        assert response.status_code == 200
        assert response.json() == 3

    @pytest.mark.asyncio
    async def test_get_total_lessons_in_not_existing_course(self, client: AsyncClient, create_lessons):
        response = await client.get(f'{self.API_PATH}/{self.NOT_EXISTING_COURSE_ID}/total_lessons')
        assert response.status_code == 200
        assert response.json() == 0
