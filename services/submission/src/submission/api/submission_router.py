from fastapi import APIRouter, Depends, status

from submission.dependencies import get_submission_service
from submission.services.submission_service import SubmissionService

submission_router = APIRouter()


@submission_router.get(
    '/',
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def get_submission(
    service: SubmissionService = Depends(get_submission_service),
) -> dict[str, str]:
    return {'hello': 'submission'}
