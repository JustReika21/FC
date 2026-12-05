import httpx
from httpx import AsyncClient, Response

from submission.exc.exceptions import LessonClientError


class LessonClient:
    BASE_URL = 'http://lesson:8000/api/v1/courses'

    def __init__(self, client: AsyncClient):
        self.client = client

    async def _request(self, method: str, url: str, **kwargs) -> Response:
        try:
            response = await self.client.request(method, url, **kwargs)
        except httpx.RequestError:
            raise LessonClientError('Сервис уроков недоступен')

        if response.is_success:
            return response

        raise LessonClientError(
            message=response.json().get('message') or 'Ошибка сервиса уроков',
            status_code=response.status_code,
        )

    async def has_access_to_lesson(
        self, course_id: int, lesson_id: int, lesson_content_id: int, authorization: str
    ) -> bool:
        response = await self._request(
            'get',
            f'{self.BASE_URL}/{course_id}/lessons/{lesson_id}/contents/{lesson_content_id}/has_access_to_content',
            headers={'Authorization': authorization},
        )
        return response.json()
