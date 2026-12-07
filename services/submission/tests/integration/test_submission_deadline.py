import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from submission.database.models import Base, Status, Submission
from submission.rabbitmq.event_repository import SubmissionEventRepository
from submission.repositories.submission_repository import SubmissionRepository
from submission.schemas.schemas import SubmissionResultUpdate


@pytest_asyncio.fixture
async def sessions():
    url = os.environ.get('SUBMISSION_TEST_DB_URL')
    if not url:
        pytest.skip('Требуется SUBMISSION_TEST_DB_URL с отдельной тестовой БД PostgreSQL')

    schema = f'test_submission_{uuid4().hex}'
    admin = create_async_engine(url)
    engine = create_async_engine(url, connect_args={'server_settings': {'search_path': schema}})
    try:
        async with admin.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{schema}"'))
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        yield async_sessionmaker(engine, expire_on_commit=False)
    finally:
        await engine.dispose()
        async with admin.begin() as conn:
            await conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        await admin.dispose()


@pytest.mark.asyncio
async def test_admission_lock_protects_the_pending_limit(sessions):
    async with sessions() as first, sessions() as second:
        assert await SubmissionRepository(first).try_admit_pending(1)
        assert not await SubmissionRepository(second).try_admit_pending(1)
        await second.rollback()
        first.add(Submission(lesson_id=1, lesson_content_id=2, user_id=3, attempt=1, code='print(1)'))
        await first.commit()

        assert not await SubmissionRepository(second).try_admit_pending(1)


@pytest.mark.asyncio
async def test_late_and_duplicate_results_preserve_existing_terminal_states(sessions):
    cutoff = datetime.now(UTC) - timedelta(minutes=10)
    result = SubmissionResultUpdate(status=Status.ACCEPTED, execution_time_ms=5, memory_bytes=0, total_passed=1)
    wrong = result.model_copy(update={'status': Status.WRONG_ANSWER})

    async with sessions() as session:
        stale = Submission(
            lesson_id=1, lesson_content_id=2, user_id=3, attempt=1, code='print(1)',
            created_at=cutoff - timedelta(seconds=1),
        )
        current = Submission(lesson_id=1, lesson_content_id=2, user_id=3, attempt=2, code='print(1)')
        session.add_all((stale, current))
        await session.commit()
        assert current.created_at > cutoff
        stale_id = stale.id
        current_id = current.id

        events = SubmissionEventRepository(session)
        await events.update_result(stale_id, result, cutoff)
        await events.update_result(current_id, result, cutoff)
        await events.update_result(current_id, wrong, cutoff)
        await SubmissionRepository(session).expire_pending(cutoff)
        await events.update_result(stale_id, result, None)
        await session.commit()

    async with sessions() as verification:
        assert (await verification.get(Submission, stale_id)).status == Status.SYSTEM_ERROR
        assert (await verification.get(Submission, current_id)).status == Status.ACCEPTED
