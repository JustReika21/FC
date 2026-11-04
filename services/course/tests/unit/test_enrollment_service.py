import pytest

from course.exc.exceptions import EnrollmentNotFoundError


class TestEnrollmentService:
    EXIST_COURSE_ID = 1
    NOT_EXISTING_COURSE_ID = 999

    @pytest.mark.asyncio
    async def test_create_enrollment_valid(
            self, enrollment_service_with_repository_stub, test_default_user
    ):
        enrollment = await enrollment_service_with_repository_stub.create_enrollment(
            self.EXIST_COURSE_ID, test_default_user
        )
        assert enrollment.id == 1

    @pytest.mark.asyncio
    async def test_is_user_enrolled_valid(
            self, enrollment_service_with_repository_stub, test_default_user
    ):
        enrolled = await enrollment_service_with_repository_stub.is_user_enrolled(
            self.EXIST_COURSE_ID, user_id=test_default_user.id
        )
        assert enrolled is True

    @pytest.mark.asyncio
    async def test_is_user_enrolled_not_existing_course(
            self, enrollment_service_with_repository_stub, test_default_user
    ):
        enrolled = await enrollment_service_with_repository_stub.is_user_enrolled(
            self.NOT_EXISTING_COURSE_ID, user_id=test_default_user.id
        )
        assert enrolled is False

    @pytest.mark.asyncio
    async def test_get_enrollment_progress_success(
            self, enrollment_service_with_repository_stub, test_default_user
    ):
        progress = await enrollment_service_with_repository_stub.get_enrollment_progress(
            self.EXIST_COURSE_ID, user=test_default_user
        )
        assert progress == 0

    @pytest.mark.asyncio
    async def test_get_enrollment_progress_success(
            self, enrollment_service_with_repository_stub, test_default_user
    ):
        with pytest.raises(EnrollmentNotFoundError):
            progress = await enrollment_service_with_repository_stub.get_enrollment_progress(
                self.NOT_EXISTING_COURSE_ID, user=test_default_user
            )

    @pytest.mark.asyncio
    @pytest.mark.parametrize('count', [
        1, 2, 5
    ])
    async def test_increment_progress_valid(
            self, enrollment_service_with_repository_stub, test_default_user,
            count
    ):
        progress = 0
        for _ in range(count):
            progress = await enrollment_service_with_repository_stub.increment_progress(
                self.EXIST_COURSE_ID, user_id=test_default_user.id
            )

        assert progress == count

    @pytest.mark.asyncio
    async def test_increment_progress_not_existing_course(
            self, enrollment_service_with_repository_stub, test_default_user
    ):
        with pytest.raises(EnrollmentNotFoundError):
            await enrollment_service_with_repository_stub.increment_progress(
                self.NOT_EXISTING_COURSE_ID, user_id=test_default_user.id
            )
