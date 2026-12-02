from typing import Annotated

from fastapi import APIRouter, Depends, Path, status

from profile.dependencies import get_profile_service, get_current_user
from profile.schemas.schemas import ProfileRead, ProfileUpdateRequest, \
    CurrentUser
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


@profile_router.patch(
    '',
    response_model=ProfileRead,
    status_code=status.HTTP_200_OK,
)
async def update_profile(
        data: ProfileUpdateRequest,
        service: ProfileService = Depends(get_profile_service),
        user: CurrentUser = Depends(get_current_user),
):
    return await service.update_profile(data, user.id)
