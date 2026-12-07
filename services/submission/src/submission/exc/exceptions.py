class SubmissionException(Exception):
    pass


class SubmissionCreationError(SubmissionException):
    pass


class SubmissionSourceTooLarge(SubmissionException):
    pass


class SubmissionUnavailable(SubmissionException):
    pass


class SubmissionPublicationError(SubmissionUnavailable):
    pass


class SubmissionAccessDenied(SubmissionException):
    pass


class SubmissionLessonNotFound(SubmissionException):
    pass


class SubmissionLessonServiceError(SubmissionException):
    pass


class SubmissionNotFound(SubmissionException):
    pass


class SubmissionUpdateError(SubmissionException):
    pass


class LessonClientError(SubmissionException):
    def __init__(self, message: str, status_code: int = 502):
        self.message = message
        self.status_code = status_code
        super().__init__(message)
