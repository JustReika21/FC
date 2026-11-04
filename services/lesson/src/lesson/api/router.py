from typing import List

from fastapi import APIRouter, status, Depends

from lesson.schemas.schemas import LessonCreateResponse, LessonCreateRequest, \
    LessonPreview, LessonContentCreateResponse, LessonContentCreateRequest, \
    LessonFullView, CurrentUser
from lesson.services.lesson_service import LessonService
from lesson.dependencies import get_lesson_service, get_current_user

lesson_router = APIRouter()


@lesson_router.post(
    '',
    status_code=status.HTTP_201_CREATED,
    response_model=LessonCreateResponse,
)
async def create_lesson(
        data: LessonCreateRequest,
        service: LessonService = Depends(get_lesson_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.create_lesson(data, user)


@lesson_router.get(
    '/course/{course_id}',
    status_code=status.HTTP_200_OK,
    response_model=List[LessonPreview]
)
async def get_lessons(
        course_id: int,
        service: LessonService = Depends(get_lesson_service),
):
    return await service.get_lessons(course_id)


@lesson_router.post(
    '/{lesson_id}/content',
    status_code=status.HTTP_201_CREATED,
    response_model=LessonContentCreateResponse,
)
async def create_lesson_content(
        lesson_id: int,
        data: LessonContentCreateRequest,
        service: LessonService = Depends(get_lesson_service),
):
    return await service.create_lesson_content(lesson_id, data)


@lesson_router.get(
    '/{lesson_id}',
    status_code=status.HTTP_200_OK,
    response_model=LessonFullView
)
async def get_full_lesson(
        lesson_id: int,
        service: LessonService = Depends(get_lesson_service),
):
    return await service.get_full_lesson(lesson_id)
