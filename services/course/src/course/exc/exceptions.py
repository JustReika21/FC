class CourseException(Exception):
    pass


class CourseCreationError(CourseException):
    pass


class CourseNotFoundError(CourseException):
    pass


class PermissionDenied(CourseException):
    pass


class EnrollmentCreationError(CourseException):
    pass


class EnrollmentNotFoundError(CourseException):
    pass
