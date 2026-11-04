import httpx
from httpx import AsyncClient, Response

from lesson.exc.exceptions import CourseServiceError, PermissionDenied
from lesson.schemas.schemas import CurrentUser


class CourseClient:
    BASE_URL = 'http://course:8000/api/v1/course'
    def __init__(self, client: AsyncClient):
        self.client = client

    async def _request(self, method: str, url: str, **kwargs) -> Response:
        try:
            response = await self.client.request(method, url, **kwargs)
        except httpx.RequestError:
            raise CourseServiceError('Сервис курсов не доступен')

        if response.is_success:
            return response

        raise CourseServiceError(
            message=response.json()['message'] or 'Ошибка сервиса курсов',
            status_code=response.status_code
        )

    async def is_course_exist(self, course_id: int) -> bool:
        response = await self._request('get', f'{self.BASE_URL}/{course_id}/exist')
        return response.json()

    async def raise_if_has_no_access_to_course(
            self,
            course_id: int,
            user: CurrentUser
    ) -> None:
        if user.role == 'admin':
            return

        response = await self._request(
            'get',
            f'{self.BASE_URL}/{course_id}/is_owner',
            params={'user_id': user.id}
        )
        has_access = response.json()

        if not has_access:
            raise PermissionDenied('Вы не можете управлять данным курсом')
        return
