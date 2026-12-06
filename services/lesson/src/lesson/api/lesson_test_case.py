from fastapi import APIRouter, Depends, Query, status

from lesson.dependencies import (
    get_current_user,
    get_lesson_test_case_service,
)
from lesson.schemas.schemas import (
    CurrentUser,
    LessonTestCaseRead,
    LessonTestCaseSet,
    LessonTestCaseSetWrite,
    LessonTestCaseWrite,
    PaginatedLessonTestCaseSet,
)
from lesson.services.lesson_test_case_service import LessonTestCaseService


lesson_test_case_router = APIRouter()
runner_test_case_router = APIRouter()


@lesson_test_case_router.post(
    '',
    response_model=LessonTestCaseSet,
    status_code=status.HTTP_201_CREATED,
)
async def create_lesson_test_cases(
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        data: LessonTestCaseSetWrite,
        service: LessonTestCaseService = Depends(get_lesson_test_case_service),
        user: CurrentUser = Depends(get_current_user),
) -> LessonTestCaseSet:
    return await service.create_lesson_test_cases(lesson_id, course_id, lesson_content_id, data, user)


@lesson_test_case_router.get(
    '/all',
    response_model=LessonTestCaseSet,
    status_code=status.HTTP_200_OK,
)
async def get_all_lesson_test_cases(
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        service: LessonTestCaseService = Depends(get_lesson_test_case_service),
        user: CurrentUser = Depends(get_current_user),
) -> LessonTestCaseSet:
    return await service.get_all_lesson_test_cases(lesson_id, course_id, lesson_content_id, user)


@lesson_test_case_router.get(
    '',
    response_model=PaginatedLessonTestCaseSet,
    status_code=status.HTTP_200_OK,
)
async def get_paginated_lesson_test_cases(
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        page: int = Query(1, ge=1),
        service: LessonTestCaseService = Depends(get_lesson_test_case_service),
        user: CurrentUser = Depends(get_current_user),
) -> PaginatedLessonTestCaseSet:
    return await service.get_paginated_lesson_test_cases(
        lesson_id, course_id, lesson_content_id, user, page,
    )


@lesson_test_case_router.get(
    '/preview',
    response_model=LessonTestCaseSet,
    status_code=status.HTTP_200_OK,
)
async def get_preview_lesson_test_cases(
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        service: LessonTestCaseService = Depends(get_lesson_test_case_service),
        user: CurrentUser = Depends(get_current_user),
) -> LessonTestCaseSet:
    return await service.get_preview_lesson_test_cases(
        lesson_id,
        course_id,
        lesson_content_id,
        user,
    )


@lesson_test_case_router.patch(
    '/{case_id}',
    response_model=LessonTestCaseRead,
    status_code=status.HTTP_200_OK,
)
async def update_lesson_test_case(
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        case_id: int,
        data: LessonTestCaseWrite,
        service: LessonTestCaseService = Depends(get_lesson_test_case_service),
        user: CurrentUser = Depends(get_current_user),
) -> LessonTestCaseRead:
    return await service.update_lesson_test_case(
        lesson_id,
        course_id,
        lesson_content_id,
        case_id,
        data,
        user,
    )


@lesson_test_case_router.delete(
    '/{case_id}',
    response_model=None,
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_lesson_test_case(
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        case_id: int,
        service: LessonTestCaseService = Depends(get_lesson_test_case_service),
        user: CurrentUser = Depends(get_current_user),
) -> None:
    await service.delete_lesson_test_case(
        lesson_id,
        course_id,
        lesson_content_id,
        case_id,
        user,
    )


@runner_test_case_router.get(
    '/all',
    response_model=LessonTestCaseSet,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
async def get_lesson_test_cases_for_runner(
        lesson_id: int,
        lesson_content_id: int,
        service: LessonTestCaseService = Depends(get_lesson_test_case_service),
) -> LessonTestCaseSet:
    return await service.get_lesson_test_cases_for_runner(lesson_id, lesson_content_id)
