from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    RABBITMQ_URL: str = 'amqp://default:[REDACTED]@rabbitmq:5672/default'
    MICROSANDBOX_PYTHON_IMAGE: str = 'python:3.14-slim'

    MICROSANDBOX_SECURITY_RESTRICTED: bool = True
    PYTHON_RUNNER_VCPU_COUNT: int = 1
    PYTHON_RUNNER_MEMORY_MIB: int = 256
    PYTHON_RUNNER_PER_TEST_TIMEOUT_SECONDS: float = 2.0
    PYTHON_RUNNER_STARTUP_TIMEOUT_SECONDS: float = 20.0
    PYTHON_RUNNER_TOTAL_TIMEOUT_SECONDS: float = 60.0
    PYTHON_RUNNER_SANDBOX_MAX_DURATION_SECONDS: int = 120
    PYTHON_RUNNER_CPU_LIMIT_SECONDS: int = 30
    PYTHON_RUNNER_MAX_OUTPUT_BYTES: int = 64 * 1024
    PYTHON_RUNNER_MAX_SOURCE_BYTES: int = 256 * 1024
    PYTHON_RUNNER_MAX_TEST_CASES: int = 10_000
    PYTHON_RUNNER_MAX_REQUEST_BYTES: int = 4 * 1024 * 1024
    PYTHON_RUNNER_ALLOWED_IMPORTS: list[str] = [
        'math', 'collections', 'itertools', 'functools', 'heapq', 'bisect',
        're', 'statistics', 'string', 'typing', 'operator', 'decimal',
        'fractions', 'enum', 'dataclasses', 'copy', 'array', 'queue',
    ]

    model_config = SettingsConfigDict(
        env_file_encoding='utf-8',
        extra='ignore',
    )


settings = Settings()
