from httpx import AsyncClient, RequestError

from submission.exc.exceptions import (
    SubmissionCreationError,
    SubmissionSourceTooLarge,
    SubmissionUnavailable,
)
from submission.schemas.schemas import SubmissionCreateRequest
from submission.settings import Settings


class SubmissionAdmission:
    def __init__(self, http_client: AsyncClient, settings: Settings):
        self.http_client = http_client
        self.settings = settings

    @property
    def requires_runner(self) -> bool:
        return self.settings.SUBMISSION_RUNNER_READY_URL is not None

    def validate_request(self, data: SubmissionCreateRequest) -> None:
        max_bytes = self.settings.SUBMISSION_MAX_SOURCE_BYTES
        try:
            too_large = len(data.code) > max_bytes or len(data.code.encode('utf-8')) > max_bytes
        except UnicodeEncodeError as exc:
            raise SubmissionCreationError('Код должен содержать корректные символы Юникода') from exc
        if too_large:
            raise SubmissionSourceTooLarge(f'Размер кода превышает {max_bytes} байт')
        if '\0' in data.code:
            raise SubmissionCreationError('Код не должен содержать нулевой символ')

        if self.requires_runner and data.language != 'python':
            raise SubmissionCreationError('Проверка решений доступна только для Python')

    async def require_ready_runner(self) -> None:
        url = self.settings.SUBMISSION_RUNNER_READY_URL
        if url is None:
            return

        message = 'Проверка решений временно недоступна'
        try:
            response = await self.http_client.get(str(url), timeout=2)
        except RequestError as exc:
            raise SubmissionUnavailable(message) from exc
        if response.status_code != 200:
            raise SubmissionUnavailable(message)
