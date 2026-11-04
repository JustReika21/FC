from httpx import Response

from lesson.exc.exceptions import PermissionDenied
from lesson.schemas.schemas import CurrentUser


class CourseClientStub:
    async def _request(self, method: str, url: str, **kwargs) -> Response:
        pass

    async def is_course_exist(self, course_id: int) -> bool:
        if course_id == 1:
            return True
        return False

    async def raise_if_has_no_access_to_course(self, course_id: int, user: CurrentUser) -> None:
        if user.role == 'admin' or (user.id == 1 and course_id == 1):
            return
        raise PermissionDenied()

    async def is_user_enrolled(self, course_id: int, user_id: int) -> bool:
        if course_id == 1 and user_id == 1:
            return True
        return False

