from typing import List

from fastapi import APIRouter, status, Depends

from lesson.schemas.schemas import LessonCreateResponse, LessonCreateRequest, \
    LessonPreview, LessonFullView, CurrentUser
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
