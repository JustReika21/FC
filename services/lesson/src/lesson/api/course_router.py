from typing import List

from fastapi import APIRouter, status, Depends

from lesson.schemas.schemas import LessonPreview
from lesson.services.course_service import CourseService
from lesson.dependencies import get_course_service

course_router = APIRouter()


@course_router.get('/{course_id}/lessons', response_model=List[LessonPreview])
@course_router.get(
    '/{course_id}',
    status_code=status.HTTP_200_OK,
    response_model=List[LessonPreview]
)
async def get_lessons(
        course_id: int,
        service: CourseService = Depends(get_course_service),
):
    return await service.get_lessons(course_id)


@course_router.get(
    '/{course_id}/total_lessons',
    status_code=status.HTTP_200_OK,
    response_model=int
)
async def get_total_lessons(
        course_id: int,
        service: CourseService = Depends(get_course_service)
):
    return await service.get_total_lessons(course_id)


@course_router.get(
    '/{course_id}/completed_lessons_count',
    status_code=status.HTTP_200_OK,
    response_model=int
)
async def get_completed_lessons_count(
        course_id: int,
        user_id: int,
        service: CourseService = Depends(get_course_service),
):
    return await service.get_completed_lessons_count(course_id, user_id)
