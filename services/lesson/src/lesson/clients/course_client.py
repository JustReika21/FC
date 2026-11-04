from httpx import AsyncClient


class CourseClient:
    BASE_URL = 'http://course:8000/api/v1/course'
    def __init__(self, client: AsyncClient):
        self.client = client

    async def is_course_exist(self, course_id: int) -> bool:
        response = await self.client.get(f'{self.BASE_URL}/{course_id}/exist')
        return response.json()
