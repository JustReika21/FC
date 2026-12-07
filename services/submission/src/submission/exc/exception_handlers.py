from fastapi import Request, status
from fastapi.responses import JSONResponse

from submission.exc.exceptions import (
    SubmissionAccessDenied,
    SubmissionLessonNotFound,
    SubmissionLessonServiceError, LessonClientError, SubmissionCreationError,
    SubmissionNotFound, SubmissionSourceTooLarge,
    SubmissionUnavailable, SubmissionUpdateError,
)


def submission_creation_error(request: Request, exc: SubmissionCreationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)},
    )


def submission_source_too_large(request: Request, exc: SubmissionSourceTooLarge):
    return JSONResponse(status_code=413, content={'message': str(exc)})


def submission_unavailable(request: Request, exc: SubmissionUnavailable):
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={'message': str(exc)},
    )


def submission_access_denied(request: Request, exc: SubmissionAccessDenied):
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={'message': str(exc)},
    )


def submission_lesson_not_found(request: Request, exc: SubmissionLessonNotFound):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'message': str(exc)},
    )


def submission_lesson_service_error(request: Request, exc: SubmissionLessonServiceError):
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={'message': str(exc)},
    )


def lesson_client_error(request: Request, exc: LessonClientError):
    return JSONResponse(
        status_code=exc.status_code,
        content={'message': exc.message}
    )


def submission_not_found(request: Request, exc: SubmissionNotFound):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={'message': str(exc)},
    )


def submission_update_error(request: Request, exc: SubmissionUpdateError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={'message': str(exc)},
    )


def register_submission_exception_handlers(app):
    app.add_exception_handler(SubmissionCreationError, submission_creation_error)
    app.add_exception_handler(SubmissionSourceTooLarge, submission_source_too_large)
    app.add_exception_handler(SubmissionUnavailable, submission_unavailable)
    app.add_exception_handler(SubmissionAccessDenied, submission_access_denied)
    app.add_exception_handler(SubmissionLessonNotFound, submission_lesson_not_found)
    app.add_exception_handler(SubmissionLessonServiceError, submission_lesson_service_error)
    app.add_exception_handler(LessonClientError, lesson_client_error)
    app.add_exception_handler(SubmissionNotFound, submission_not_found)
