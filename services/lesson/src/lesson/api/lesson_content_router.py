from fastapi import APIRouter, Depends
from fastapi import status

from lesson.dependencies import get_lesson_content_service, get_current_user
from lesson.schemas.schemas import CurrentUser, LessonContentCreateResponse, \
    LessonContentCreateRequest
from lesson.services.lesson_content_service import LessonContentService

lesson_content_router = APIRouter()


@lesson_content_router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=LessonContentCreateResponse,
)
async def create_lesson_content(
        lesson_id: int,
        data: LessonContentCreateRequest,
        service: LessonContentService = Depends(get_lesson_content_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.create_lesson_content(lesson_id, data, user)


@lesson_content_router.delete(
    '/{content_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None
)
async def delete_lesson_content(
        lesson_id: int,
        content_id: int,
        service: LessonContentService = Depends(get_lesson_content_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.delete_lesson_content(lesson_id, content_id, user)
