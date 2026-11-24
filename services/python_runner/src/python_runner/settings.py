from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    RABBITMQ_URL: str = ''
    LESSON_SERVICE_ORIGIN: str = 'http://lesson:8000'
    PYTHON_RUNNER_EXECUTION_ENABLED: bool = True
    MICROSANDBOX_PYTHON_IMAGE: str = (
        'docker.io/library/python@sha256:d712121441a48a45f8452726ccc9fcf7094d8da24ccc2a588bea02fe18d3fb91'
    )
    PYTHON_RUNNER_VCPU_COUNT: int = 1
    PYTHON_RUNNER_MEMORY_MIB: int = 256
    PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS: float = 2.0
    PYTHON_RUNNER_STARTUP_TIMEOUT_SECONDS: float = 20.0
    PYTHON_RUNNER_TOTAL_TIMEOUT_SECONDS: float = 60.0
    PYTHON_RUNNER_SANDBOX_MAX_DURATION_SECONDS: float = 120
    PYTHON_RUNNER_CPU_LIMIT_SECONDS: int = 30
    PYTHON_RUNNER_MAX_OUTPUT_BYTES: int = 64 * 1024
    PYTHON_RUNNER_MAX_SOURCE_BYTES: int = 256 * 1024
    PYTHON_RUNNER_MAX_TEST_CASES: int = 10_000
    PYTHON_RUNNER_MAX_REQUEST_BYTES: int = 4 * 1024 * 1024

    model_config = SettingsConfigDict(env_file_encoding='utf-8', extra='ignore')


settings = Settings()
