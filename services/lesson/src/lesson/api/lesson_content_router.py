from fastapi import APIRouter, Depends
from fastapi import status

from lesson.dependencies import get_lesson_content_service, get_current_user
from lesson.schemas.schemas import CurrentUser, LessonContentCreateResponse, \
    LessonContentCreateRequest, LessonContentUpdateResponse, \
    LessonContentUpdateRequest
from lesson.services.lesson_content_service import LessonContentService

lesson_content_router = APIRouter()


@lesson_content_router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=LessonContentCreateResponse,
)
async def create_lesson_content(
        lesson_id: int,
        course_id: int,
        data: LessonContentCreateRequest,
        service: LessonContentService = Depends(get_lesson_content_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.create_lesson_content(lesson_id, course_id, data, user)


@lesson_content_router.patch(
    '/{content_id}',
    status_code=status.HTTP_200_OK,
    response_model=LessonContentUpdateResponse,
)
async def update_lesson_content(
        lesson_id: int,
        course_id: int,
        content_id: int,
        data: LessonContentUpdateRequest,
        service: LessonContentService = Depends(get_lesson_content_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.update_lesson_content(lesson_id, course_id, content_id, data, user)


@lesson_content_router.delete(
    '/{content_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None
)
async def delete_lesson_content(
        lesson_id: int,
        course_id: int,
        content_id: int,
        service: LessonContentService = Depends(get_lesson_content_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.delete_lesson_content(lesson_id, course_id, content_id, user)


@lesson_content_router.get(
    '/{content_id}/has_access_to_content',
    status_code=status.HTTP_200_OK,
    response_model=bool
)
async def user_has_access_to_lesson_content(
        content_id: int,
        lesson_id: int,
        course_id: int,
        user: CurrentUser = Depends(get_current_user),
        service: LessonContentService = Depends(get_lesson_content_service),
):
    return await service.user_has_access_to_lesson_content(lesson_id, course_id, content_id, user)
