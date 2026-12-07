from fastapi import HTTPException, Request, status

from auth.settings import settings


async def protect_auth_mutation(request: Request) -> None:
    origins = request.headers.getlist('origin')
    if settings.auth_public_origin and origins and origins != [settings.auth_public_origin]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, 'Источник запроса не разрешён')
