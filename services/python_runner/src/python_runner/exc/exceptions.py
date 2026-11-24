class PythonRunnerException(Exception):
    pass


class OutputLimitExceeded(PythonRunnerException):
    pass


class SandboxCleanupError(PythonRunnerException):
    pass


class LessonClientError(PythonRunnerException):
    def __init__(self, message: str, status_code: int = 502):
        self.message = message
        self.status_code = status_code
        super().__init__(message)