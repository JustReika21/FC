from fastapi import APIRouter, status, Depends, Query

from course.rabbitmq.producer import CourseProducer
from course.schemas.schemas import CourseCreateRequest, CourseCreateResponse, \
    CourseRead, PaginatedCoursePreview, CurrentUser, CourseUpdateRequest
from course.services.course_service import CourseService
from course.dependencies import get_course_service, get_current_user

course_router = APIRouter()


@course_router.post(
    '',
    response_model=CourseCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_course(
        data: CourseCreateRequest,
        service: CourseService = Depends(get_course_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.create_course(data, user)


@course_router.get(
    '',
    response_model=PaginatedCoursePreview,
    status_code=status.HTTP_200_OK,
)
async def get_courses(
        page: int = Query(1, ge=1),
        service: CourseService = Depends(get_course_service),
):
    return await service.get_courses(page)


@course_router.get(
    '/{course_id}',
    response_model=CourseRead,
    status_code=status.HTTP_200_OK,
)
async def get_course(
        course_id: int,
        service: CourseService = Depends(get_course_service),
):
    return await service.get_course(course_id)


@course_router.patch(
    '/{course_id}',
    response_model=CourseRead,
    status_code=status.HTTP_200_OK,
)
async def update_course(
        course_id: int,
        data: CourseUpdateRequest,
        service: CourseService = Depends(get_course_service),
):
    return await service.update_course(course_id, data)


@course_router.get(
    '/{course_id}/exist',
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def is_course_exist(
        course_id: int,
        service: CourseService = Depends(get_course_service),
):
    return await service.is_course_exist(course_id)


@course_router.get(
    '/{course_id}/is_owner',
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def is_owner(
        course_id: int,
        user_id: int,
        service: CourseService = Depends(get_course_service),
):
    return await service.is_owner(course_id, user_id)


@course_router.delete(
    '/{course_id}',
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_course(
        course_id: int,
        service: CourseService = Depends(get_course_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.delete_course(course_id, user)
