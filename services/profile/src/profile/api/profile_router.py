from fastapi import APIRouter, Depends, status

from profile.dependencies import get_profile_service
from profile.schemas.schemas import ProfileRead
from profile.services.profile_service import ProfileService

profile_router = APIRouter()


@profile_router.get(
    '/{user_id}',
    response_model=ProfileRead,
    status_code=status.HTTP_200_OK,
)
async def get_profile(
        user_id: int,
        service: ProfileService = Depends(get_profile_service),
):
    return await service.get_profile(user_id)


