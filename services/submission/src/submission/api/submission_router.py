from fastapi import APIRouter, Depends, Request, status

from submission.dependencies import get_submission_service, get_current_user
from submission.schemas.schemas import CurrentUser, SubmissionCreateRequest, SubmissionPreview, SubmissionRead
from submission.services.submission_service import SubmissionService

submission_router = APIRouter()


@submission_router.get('/preview', response_model=list[SubmissionPreview])
async def submission_previews(
    course_id: int,
    lesson_id: int,
    content_id: int,
    request: Request,
    service: SubmissionService = Depends(get_submission_service),
    user: CurrentUser = Depends(get_current_user),
) -> list[SubmissionPreview]:
    return await service.submission_previews(
        course_id, lesson_id, content_id, user, request.headers['Authorization'],
    )


@submission_router.get('/{submission_id}', response_model=SubmissionRead)
async def get_submission(
    submission_id: int,
    service: SubmissionService = Depends(get_submission_service),
    user: CurrentUser = Depends(get_current_user),
) -> SubmissionRead:
    return await service.get_submission(submission_id, user)


@submission_router.post(
    '',
    response_model=SubmissionRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_submission(
    course_id: int,
    lesson_id: int,
    content_id: int,
    submission: SubmissionCreateRequest,
    request: Request,
    service: SubmissionService = Depends(get_submission_service),
    user: CurrentUser = Depends(get_current_user),
) -> SubmissionRead:
    return await service.create_submission(
        course_id, lesson_id, content_id, submission, user, request.headers['Authorization'],
    )
