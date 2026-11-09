from starlette.responses import JSONResponse

from fastapi import Request, status

from lesson.exc.exceptions import LessonCreationError, LessonNotFound, \
    LessonContentCreationError, PermissionDenied, CourseServiceError, \
    LessonContentNotFound, LessonCompletionError, LessonTestCasesNotFound, \
    LessonTestCasesConflict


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

def lesson_content_not_found_error(request: Request, exc: LessonContentNotFound):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'message': str(exc)}
    )


def lesson_completion_error(request: Request, exc: LessonCompletionError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)}
    )


def lesson_test_cases_not_found(request: Request, exc: LessonTestCasesNotFound):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'message': str(exc)}
    )


def lesson_test_cases_conflict(request: Request, exc: LessonTestCasesConflict):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={'message': str(exc)}
    )


def permission_denied(request: Request, exc: PermissionDenied):
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={'message': str(exc)}
    )


def course_error(request: Request, exc: CourseServiceError):
    return JSONResponse(
        status_code=exc.status_code,
        content={'message': exc.message}
    )


def register_lesson_exception_handlers(app):
    app.add_exception_handler(LessonCreationError, lesson_creation_error)
    app.add_exception_handler(LessonNotFound, lesson_not_found_error)
    app.add_exception_handler(LessonContentCreationError, lesson_content_creation_error)
    app.add_exception_handler(PermissionDenied, permission_denied)
    app.add_exception_handler(CourseServiceError, course_error)
    app.add_exception_handler(LessonContentNotFound, lesson_content_not_found_error)
    app.add_exception_handler(LessonCompletionError, lesson_completion_error)
    app.add_exception_handler(LessonTestCasesNotFound, lesson_test_cases_not_found)
    app.add_exception_handler(LessonTestCasesConflict, lesson_test_cases_conflict)