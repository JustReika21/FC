from starlette.responses import JSONResponse

from fastapi import Request, status

from lesson.exc.exceptions import LessonCreationError, LessonNotFound, \
    LessonContentCreationError


def lesson_creation_error(request: Request, exc: LessonCreationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)}
    )


def lesson_not_found_error(request: Request, exc: LessonNotFound):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'message': str(exc)}
    )


def lesson_content_creation_error(request: Request, exc: LessonContentCreationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)}
    )

def register_lesson_exception_handlers(app):
    app.add_exception_handler(LessonCreationError, lesson_creation_error)
    app.add_exception_handler(LessonNotFound, lesson_not_found_error)
    app.add_exception_handler(LessonContentCreationError, lesson_content_creation_error)
