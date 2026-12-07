from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from auth.exc.exceptions import (InvalidToken, TokenExpired, TokenNotFound,
                                 UserCreationError, UserLoginError,
                                 UserNotFound)


VALIDATION_MESSAGES = {
    'missing': 'Обязательное поле',
    'json_invalid': 'Некорректный JSON',
    'string_type': 'Значение должно быть строкой',
    'string_too_short': 'Слишком короткое значение',
    'string_too_long': 'Слишком длинное значение',
}
CUSTOM_VALIDATION_ERRORS = {'invalid_email', 'password_encoding', 'password_too_long'}


async def handle_request_validation_error(request: Request, exc: RequestValidationError):
    detail = []
    for error in exc.errors():
        error_type = error['type']
        message = error['msg'] if error_type in CUSTOM_VALIDATION_ERRORS else VALIDATION_MESSAGES.get(
            error_type, 'Некорректное значение',
        )
        detail.append({'type': error_type, 'loc': error['loc'], 'msg': message})
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={'detail': detail})


async def handle_user_creation_error(request: Request, exc: UserCreationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'detail': str(exc)},
    )


async def handle_user_login_error(request: Request, exc: UserLoginError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'detail': str(exc)},
    )


async def handle_user_does_not_found(request: Request, exc: UserNotFound):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'detail': str(exc)},
    )


async def handle_invalid_token(request: Request, exc: InvalidToken):
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        headers={"WWW-Authenticate": "Bearer"},
        content={'detail': str(exc)},
    )


async def handle_token_not_found(request: Request, exc: TokenNotFound):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'detail': str(exc)},
    )


async def hande_token_expired(request: Request, exc: TokenExpired):
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        headers={"WWW-Authenticate": "Bearer"},
        content={'detail': str(exc)},
    )


def register_auth_exception_handlers(app):
    app.add_exception_handler(RequestValidationError, handle_request_validation_error)
    app.add_exception_handler(UserLoginError, handle_user_login_error)
    app.add_exception_handler(UserCreationError, handle_user_creation_error)
    app.add_exception_handler(UserNotFound, handle_user_does_not_found)
    app.add_exception_handler(InvalidToken, handle_invalid_token)
    app.add_exception_handler(TokenNotFound, handle_token_not_found)
    app.add_exception_handler(TokenExpired, hande_token_expired)
