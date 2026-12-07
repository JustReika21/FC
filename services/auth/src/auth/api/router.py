from auth.settings import settings
from auth.api.request_guard import protect_auth_mutation
from auth.dependencies import get_user_service
from auth.schemas.schemas import TokenInfo, UserCreate, UserLogin, UserRead
from auth.services.service import UserService
from auth.services.utils import (ACCESS_TOKEN_TYPE, create_access_token,
                                 create_refresh_token, decode_jwt,
                                 validate_token_type)
from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

auth_router = APIRouter(tags=['Authentication'])

security = HTTPBearer()

REFRESH_COOKIE = dict(
    key='refresh_token',
    httponly=True,
    secure=settings.refresh_cookie_secure,
    samesite='lax',
    path='/api/v1/auth',
)

@auth_router.post(
    '/register',
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(protect_auth_mutation)],
)
async def user_create_view(
        data: UserCreate,
        user_service: UserService = Depends(get_user_service)
) -> None:
    await user_service.create_user(data)


@auth_router.post(
    '/login',
    status_code=status.HTTP_200_OK,
    response_model=TokenInfo,
    dependencies=[Depends(protect_auth_mutation)],
)
async def user_login(
        data: UserLogin,
        response: Response,
        user_service: UserService = Depends(get_user_service)
):
    user = await user_service.validate_auth_user(data)

    access_token = create_access_token(user)
    refresh_token = create_refresh_token(user)

    await user_service.save_refresh_token(user.id, refresh_token)

    response.set_cookie(value=refresh_token, max_age=60 * 60 * 24 * 30, **REFRESH_COOKIE)

    return TokenInfo(access_token=access_token, token_type="Bearer")


@auth_router.post(
    '/logout',
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(protect_auth_mutation)],
)
async def user_logout(
        request: Request,
        response: Response,
        user_service: UserService = Depends(get_user_service)
):
    refresh_token = request.cookies.get('refresh_token')

    await user_service.delete_refresh_token(refresh_token)

    response.delete_cookie(**REFRESH_COOKIE)


@auth_router.get(
    '/me',
    status_code=status.HTTP_200_OK,
    response_model=UserRead
)
async def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(security),
        user_service: UserService = Depends(get_user_service)
):
    token = credentials.credentials
    user = await user_service.get_auth_user(token, ACCESS_TOKEN_TYPE)
    return user


@auth_router.post(
    '/refresh',
    status_code=status.HTTP_200_OK,
    response_model=TokenInfo,
    dependencies=[Depends(protect_auth_mutation)],
)
async def refresh_jwt(
        request: Request,
        user_service: UserService = Depends(get_user_service)
):
    refresh_token = request.cookies.get('refresh_token')

    access_token = await user_service.refresh(refresh_token)

    return access_token


@auth_router.get('/verify', status_code=status.HTTP_200_OK)
async def verify(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = decode_jwt(credentials.credentials)
    validate_token_type(payload, ACCESS_TOKEN_TYPE)
    data = {
        'X-User-Id': str(payload.get('sub')),
        'X-User-Role': str(payload.get('role')),
    }
    return JSONResponse(content=data, headers=data)
