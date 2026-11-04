from starlette.responses import JSONResponse

from course.exc.exceptions import CourseCreationError, CourseNotFoundError, \
    PermissionDenied, EnrollmentCreationError, EnrollmentNotFoundError
from fastapi import Request, status


def course_creation_error(request: Request, exc: CourseCreationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)}
    )

def course_not_found_error(request: Request, exc: CourseNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'message': str(exc)}
    )


def permission_denied(request: Request, exc: PermissionDenied):
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={'message': str(exc)}
    )


def enrollment_creation_error(request: Request, exc: EnrollmentCreationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)}
    )


def enrollment_not_found_error(request: Request, exc: EnrollmentNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'message': str(exc)}
    )


def register_course_exception_handlers(app):
    app.add_exception_handler(CourseCreationError, course_creation_error)
    app.add_exception_handler(CourseNotFoundError, course_not_found_error)
    app.add_exception_handler(PermissionDenied, permission_denied)
    app.add_exception_handler(EnrollmentCreationError, enrollment_creation_error)
    app.add_exception_handler(EnrollmentNotFoundError, enrollment_not_found_error)
