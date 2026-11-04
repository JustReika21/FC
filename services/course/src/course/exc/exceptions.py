class CourseException(Exception):
    pass


class CourseCreationError(CourseException):
    pass


class CourseNotFoundError(CourseException):
    pass
