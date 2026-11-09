class LessonException(Exception):
    pass


class LessonCreationError(LessonException):
    pass


class LessonNotFound(LessonException):
    pass


class LessonContentCreationError(LessonException):
    pass


class LessonContentNotFound(LessonException):
    pass


class PermissionDenied(LessonException):
    pass


class LessonCompletionError(LessonException):
    pass


class LessonTestCasesNotFound(LessonException):
    pass


class LessonTestCasesConflict(LessonException):
    pass


class CourseServiceError(LessonException):
    def __init__(self, message: str, status_code: int = 502):
        self.message = message
        self.status_code = status_code
        super().__init__(message)
