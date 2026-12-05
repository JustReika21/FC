from pydantic import BaseModel, ConfigDict


class PythonRunnerBase(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True)


class ProcessResult(PythonRunnerBase):
    exit_code: int
    stdout: bytes
    memory_bytes: int = 0


class TestCase(PythonRunnerBase):
    position: int
    stdin: bytes
    input_text: str
    expected: str
    expected_json: str | None = None


class WrongAnswerDetails(PythonRunnerBase):
    input: str
    expected_output: str
    actual_output: str | None


class JudgeResult(PythonRunnerBase):
    status: str
    total_passed: int = 0
    execution_time_ms: int = 0
    memory_bytes: int = 0
    error_message: str | None = None
    failed_test_position: int | None = None
    wrong_answer_details: WrongAnswerDetails | None = None
