from fastapi import APIRouter, Depends, status

from submission.dependencies import get_submission_service, get_current_user
from submission.schemas.schemas import SubmissionRead, CurrentUser, \
    SubmissionCreateRequest
from submission.services.submission_service import SubmissionService

submission_router = APIRouter()


@submission_router.post(
    '/',
    response_model=SubmissionRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_submission(
    submission: SubmissionCreateRequest,
    service: SubmissionService = Depends(get_submission_service),
    user: CurrentUser = Depends(get_current_user),
) -> SubmissionRead:
    return await service.create_submission(submission, user)
