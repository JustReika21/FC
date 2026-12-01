from fastapi import APIRouter, Depends, status

from profile.dependencies import get_profile_service
from profile.services.profile_service import ProfileService

profile_router = APIRouter()


@profile_router.get(
    '/',
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
async def get_profile(
    service: ProfileService = Depends(get_profile_service),
) -> dict[str, str]:
    return {'hello': 'profile'}
