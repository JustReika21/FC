from fastapi import Request, status
from fastapi.responses import JSONResponse

from profile.exc.exceptions import ProfileAccessDenied, ProfileCreationError, \
    ProfileNotFoundError, ProfileUpdateError


def profile_creation_error(request: Request, exc: ProfileCreationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)},
    )


def profile_not_found_error(request: Request, exc: ProfileNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'message': str(exc)},
    )


def profile_update_error(request: Request, exc: ProfileUpdateError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)},
    )


def profile_access_denied(request: Request, exc: ProfileAccessDenied):
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={'message': str(exc)},
    )


def register_profile_exception_handlers(app):
    app.add_exception_handler(ProfileCreationError, profile_creation_error)
    app.add_exception_handler(ProfileNotFoundError, profile_not_found_error)
    app.add_exception_handler(ProfileAccessDenied, profile_access_denied)
    app.add_exception_handler(ProfileUpdateError, profile_update_error)

