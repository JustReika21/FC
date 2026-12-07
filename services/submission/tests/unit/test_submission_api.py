from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient, MockTransport, Response

from submission.database.models import Status
from submission.dependencies import get_current_user, get_submission_service
from submission.exc.exceptions import SubmissionPublicationError, SubmissionUnavailable
from submission.main import app
from submission.repositories.submission_repository import SubmissionRepository
from submission.schemas.schemas import CurrentUser
from submission.services.admission import SubmissionAdmission
from submission.services.submission_service import SubmissionService
from submission.settings import Settings


SUBMISSIONS = '/api/v1/courses/1/lessons/2/contents/3/submissions'
AUTH = {'Authorization': 'Bearer test'}


@pytest_asyncio.fixture
async def api():
    repo = Mock(spec=SubmissionRepository)
    repo.db = AsyncMock()
    repo.try_admit_pending.return_value = True
    repo.get_last_attempt.return_value = 0

    def assign_values(submission):
        submission.id = 42
        submission.created_at = datetime.now(UTC)
        submission.status = Status.RUNNING
        submission.execution_time_ms = 0
        submission.memory_bytes = 0
        submission.total_passed = 0
        return submission

    repo.create_submission.side_effect = assign_values
    producer = Mock(require_queue_capacity=AsyncMock(), publish=AsyncMock())
    lesson = Mock(has_access_to_lesson=AsyncMock(return_value=True))
    probe = Mock(return_value=Response(200))
    settings = Settings(
        SUBMISSION_RUNNER_READY_URL='http://python-runner:8000/readyz',
        SUBMISSION_MAX_SOURCE_BYTES=8,
    )

    async with AsyncClient(transport=MockTransport(probe)) as runner:
        service = SubmissionService(repo, lesson, producer, SubmissionAdmission(runner, settings))
        app.dependency_overrides[get_submission_service] = lambda: service
        app.dependency_overrides[get_current_user] = lambda: CurrentUser(id=10)

        try:
            async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
                yield client, repo, producer, lesson, probe
        finally:
            app.dependency_overrides.clear()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('data', 'status'),
    [
        ({'code': 'а' * 5, 'language': 'Python'}, 413),
        ({'code': 'print(1)', 'language': 'Java'}, 400),
        ({'code': 'a\0b', 'language': 'python'}, 400),
    ],
)
async def test_invalid_submission_is_rejected_before_upstream_calls(api, data, status):
    client, repo, producer, lesson, probe = api
    response = await client.post(SUBMISSIONS, json=data, headers=AUTH)

    assert response.status_code == status
    probe.assert_not_called()
    lesson.has_access_to_lesson.assert_not_awaited()
    repo.create_submission.assert_not_called()
    producer.publish.assert_not_awaited()


@pytest.mark.asyncio
async def test_unavailable_runner_rejects_submission_before_insertion(api):
    client, repo, producer, _, probe = api
    probe.return_value = Response(503)
    response = await client.post(SUBMISSIONS, json={'code': 'print(1)', 'language': 'python'}, headers=AUTH)

    assert response.status_code == 503
    repo.create_submission.assert_not_called()
    producer.require_queue_capacity.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize('limiter', ['broker', 'database'])
async def test_full_queue_rejects_submission_before_insertion(api, limiter):
    client, repo, producer, _, _ = api
    if limiter == 'broker':
        producer.require_queue_capacity.side_effect = SubmissionUnavailable('Очередь заполнена')
    else:
        repo.try_admit_pending.return_value = False

    response = await client.post(SUBMISSIONS, json={'code': 'print(1)', 'language': 'python'}, headers=AUTH)

    assert response.status_code == 503
    repo.create_submission.assert_not_called()
    producer.publish.assert_not_awaited()


@pytest.mark.asyncio
async def test_accepted_submission_uses_normalized_route(api):
    client, repo, producer, _, _ = api
    data = {'code': 'print(1)', 'language': ' Python '}
    response = await client.post(SUBMISSIONS, json=data, headers=AUTH)

    assert response.status_code == 201
    assert response.json()['status'] == 'running'
    repo.create_submission.assert_called_once()
    producer.publish.assert_awaited_with(
        'submission.created.python',
        message={'submission_id': 42, 'code': 'print(1)', 'lesson_id': 2, 'lesson_content_id': 3},
        deadline_seconds=600,
    )


@pytest.mark.asyncio
async def test_publish_failure_marks_the_saved_row_terminal(api):
    client, repo, producer, _, _ = api
    message = 'Не удалось передать решение на проверку'
    producer.publish.side_effect = SubmissionPublicationError(message)

    response = await client.post(SUBMISSIONS, json={'code': 'print(1)', 'language': 'python'}, headers=AUTH)

    assert response.status_code == 503
    assert response.json() == {'message': message}
    repo.fail_pending.assert_awaited_once_with(42, message)
    assert repo.db.commit.await_count == 2
