from fastapi import APIRouter, status, Depends

from lesson.schemas.schemas import LessonCreateResponse, LessonCreateRequest, \
    LessonFullView, CurrentUser, LessonUpdateResponse, \
    LessonUpdateRequest
from lesson.services.lesson_service import LessonService
from lesson.dependencies import get_lesson_service, get_current_user

lesson_router = APIRouter()


@lesson_router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=LessonCreateResponse,
)
async def create_lesson(
        course_id: int,
        data: LessonCreateRequest,
        service: LessonService = Depends(get_lesson_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.create_lesson(course_id, data, user)


@lesson_router.get(
    '/{lesson_id}',
    status_code=status.HTTP_200_OK,
    response_model=LessonFullView
)
async def get_full_lesson(
        lesson_id: int,
        course_id: int,
        user: CurrentUser = Depends(get_current_user),
        service: LessonService = Depends(get_lesson_service),
):
    return await service.get_full_lesson(lesson_id, course_id, user)


@lesson_router.patch(
    '/{lesson_id}',
    status_code=status.HTTP_200_OK,
    response_model=LessonUpdateResponse,
)
async def update_lesson(
        lesson_id: int,
        course_id: int,
        data: LessonUpdateRequest,
        service: LessonService = Depends(get_lesson_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.update_lesson(lesson_id, course_id, data, user)


@lesson_router.delete(
    '/{lesson_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None
)
async def delete_lesson(
        lesson_id: int,
        course_id: int,
        service: LessonService = Depends(get_lesson_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.delete_lesson(lesson_id, course_id, user)


@lesson_router.post(
    '/{lesson_id}/completed',
    status_code=status.HTTP_201_CREATED,
    response_model=None
)
async def user_lesson_complete(
        lesson_id: int,
        course_id: int,
        user: CurrentUser = Depends(get_current_user),
        service: LessonService = Depends(get_lesson_service),
):
    return await service.user_lesson_complete(lesson_id, course_id, user)
