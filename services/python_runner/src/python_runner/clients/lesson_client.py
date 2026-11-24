import httpx
from httpx import AsyncClient, Response

from python_runner.exc.exceptions import LessonClientError
from python_runner.settings import settings


class LessonClient:
    def __init__(self, client: AsyncClient):
        self.client = client
        self.base_url = f"{settings.LESSON_SERVICE_ORIGIN.rstrip('/')}/api/v1/lessons"

    async def _request(self, method: str, url: str, **kwargs) -> Response:
        try:
            response = await self.client.request(method, url, **kwargs)
        except httpx.RequestError:
            raise LessonClientError('Сервис уроков недоступен')

        if response.is_success:
            return response

        raise LessonClientError(message='Ошибка сервиса уроков', status_code=response.status_code)

    async def get_lesson_test_cases(self, lesson_id: int, lesson_content_id: int) -> list:
        response = await self._request(
            'get',
            f'{self.base_url}/{lesson_id}/contents/{lesson_content_id}/test_cases/test_cases_for_runner',
        )
        return response.json()['test_cases']
