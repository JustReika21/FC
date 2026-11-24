import logging

from python_runner.clients.lesson_client import LessonClient
from python_runner.execution.code_runner import PythonCodeRunner
from python_runner.rabbitmq.producer import PythonRunnerProducer
from python_runner.schemas.schemas import JudgeResult


logger = logging.getLogger(__name__)


class PythonRunnerEventService:
    def __init__(
        self,
        lesson_client: LessonClient,
        producer: PythonRunnerProducer,
        code_runner: PythonCodeRunner,
    ):
        self.lesson_client = lesson_client
        self.producer = producer
        self.code_runner = code_runner

    async def handle_submission_created(self, payload: dict) -> None:
        submission_id = payload.get('submission_id')
        lesson_id = payload.get('lesson_id')
        lesson_content_id = payload.get('lesson_content_id')
        code = payload.get('code')

        verdict = await self._judge(code, lesson_id, lesson_content_id, submission_id)

        await self.producer.publish(
            'submission.result',
            message={**verdict.model_dump(mode='json'), 'submission_id': submission_id},
        )

    async def _judge(self, code, lesson_id, lesson_content_id, submission_id) -> JudgeResult:
        try:
            test_cases = await self.lesson_client.get_lesson_test_cases(
                lesson_id,
                lesson_content_id,
            )
            return await self.code_runner.run(code, test_cases)
        except Exception:
            logger.exception('Не удалось обработать решение %s', submission_id)
            return JudgeResult(status='system_error', error_message='Не удалось обработать решение')
