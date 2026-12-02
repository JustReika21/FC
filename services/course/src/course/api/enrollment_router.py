from fastapi import APIRouter, Depends, Query, status

from course.dependencies import get_enrollment_service, get_current_user
from course.schemas.schemas import EnrollmentResponse, CurrentUser, PaginatedUserEnrollments
from course.services.enrollment_service import EnrollmentService

enrollment_router = APIRouter()


@enrollment_router.post(
    '/{course_id}',
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_enrollment(
        course_id: int,
        service: EnrollmentService = Depends(get_enrollment_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.create_enrollment(course_id, user)


@enrollment_router.get(
    '/{user_id}',
    response_model=PaginatedUserEnrollments,
    status_code=status.HTTP_200_OK,
)
async def get_user_enrollments(
        user_id: int,
        page: int = Query(1, ge=1),
        service: EnrollmentService = Depends(get_enrollment_service),
):
    return await service.get_user_enrollments(user_id, page)


@enrollment_router.get(
    '/{course_id}/is_user_enrolled',
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def is_user_enrolled(
        course_id: int,
        user_id: int,
        service: EnrollmentService = Depends(get_enrollment_service),
):
    return await service.is_user_enrolled(course_id, user_id)


@enrollment_router.get(
    '/{course_id}/total_completed_lessons',
    response_model=int,
    status_code=status.HTTP_200_OK,
)
async def get_total_completed_lessons(
        course_id: int,
        user: CurrentUser = Depends(get_current_user),
        service: EnrollmentService = Depends(get_enrollment_service),
):
    return await service.get_total_completed_lessons(course_id, user)


@enrollment_router.get(
    '/{course_id}/progress',
    response_model=float,
    status_code=status.HTTP_200_OK,
)
async def get_enrollment_progress(
        course_id: int,
        user: CurrentUser = Depends(get_current_user),
        service: EnrollmentService = Depends(get_enrollment_service),
):
    return await service.get_enrollment_progress(course_id, user)
