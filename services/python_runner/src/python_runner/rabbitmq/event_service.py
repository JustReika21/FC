from python_runner.clients.lesson_client import LessonClient
from python_runner.rabbitmq.code_runner import PythonCodeRunner
from python_runner.rabbitmq.producer import PythonRunnerProducer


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

        try:
            test_cases = await self.lesson_client.get_lesson_test_cases(
                lesson_id,
                lesson_content_id,
            )
            print(test_cases)
            result = await self.code_runner.run(code, test_cases)
        except Exception as exc:
            result = {
                'status': 'system_error',
                'total_passed': 0,
                'execution_time_ms': 0,
                'memory_bytes': 0,
                'error_message': str(exc)[:4096],
                'failed_test_id': None,
            }
        print(result)
        await self.producer.publish(
            'submission.result',
            message={**result, 'submission_id': submission_id},
        )
