from starlette.responses import JSONResponse

from course.exc.exceptions import CourseCreationError, CourseNotFoundError, \
    PermissionDenied, EnrollmentCreationError, EnrollmentNotFoundError, \
    InvalidCourseCoverError, CourseCoverTooLargeError, CourseCoverStorageError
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


def invalid_course_cover(request: Request, exc: InvalidCourseCoverError):
    return JSONResponse(status_code=422, content={'message': str(exc)})


def course_cover_too_large(request: Request, exc: CourseCoverTooLargeError):
    return JSONResponse(status_code=413, content={'message': str(exc)})


def course_cover_storage_error(request: Request, exc: CourseCoverStorageError):
    return JSONResponse(status_code=500, content={'message': str(exc)})


def register_course_exception_handlers(app):
    app.add_exception_handler(CourseCreationError, course_creation_error)
    app.add_exception_handler(CourseNotFoundError, course_not_found_error)
    app.add_exception_handler(PermissionDenied, permission_denied)
    app.add_exception_handler(EnrollmentCreationError, enrollment_creation_error)
    app.add_exception_handler(EnrollmentNotFoundError, enrollment_not_found_error)
    app.add_exception_handler(InvalidCourseCoverError, invalid_course_cover)
    app.add_exception_handler(CourseCoverTooLargeError, course_cover_too_large)
    app.add_exception_handler(CourseCoverStorageError, course_cover_storage_error)
