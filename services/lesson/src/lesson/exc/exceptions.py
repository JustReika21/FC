class LessonException(Exception):
    pass


class LessonCreationError(LessonException):
    pass


class LessonNotFound(LessonException):
    pass


class LessonContentCreationError(LessonException):
    pass
