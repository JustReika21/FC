import pytest


class TestEnrollmentAPI:
    API_PATH = 'api/v1/enrollments'
    NOT_EXISTING_COURSE_ID = 999

    @pytest.mark.asyncio
    async def test_create_enrollment_valid(self, client, create_course, test_default_user):
        course = await create_course()
        response = await client.post(
            f'{self.API_PATH}/{course.id}',
            json={'user': test_default_user.model_dump()}
        )

        assert response.status_code == 201
        assert response.json()['id'] == 1

    @pytest.mark.asyncio
    @pytest.mark.filterwarnings('ignore') # Warning: Transaction already deassociated from connection
    async def test_create_enrollment_already_exist(
            self, client, create_course, create_enrollment, test_default_user
    ):
        course = await create_course()
        await create_enrollment(course=course, user=test_default_user)

        response = await client.post(
            f'{self.API_PATH}/{course.id}',
            json={'user': test_default_user.model_dump()}
        )

        assert response.status_code == 400

    @pytest.mark.asyncio
    @pytest.mark.filterwarnings('ignore')  # Warning: Transaction already deassociated from connection
    async def test_create_enrollment_not_existing_course(self, client, test_default_user):
        response = await client.post(
            f'{self.API_PATH}/{self.NOT_EXISTING_COURSE_ID}',
            json={'user': test_default_user.model_dump()}
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_is_user_enrolled_returns_true(
            self, client, create_course, test_default_user, create_enrollment
    ):
        course = await create_course()
        await create_enrollment(course=course, user=test_default_user)
        response = await client.get(
            f'{self.API_PATH}/{course.id}/is_user_enrolled',
            params={'user_id': test_default_user.id}
        )

        assert response.status_code == 200
        assert response.json() is True

    @pytest.mark.asyncio
    async def test_is_user_enrolled_returns_false(
            self, client, create_course, test_default_user
    ):
        course = await create_course()
        response = await client.get(
            f'{self.API_PATH}/{course.id}/is_user_enrolled',
            params={'user_id': test_default_user.id}
        )

        assert response.status_code == 200
        assert response.json() is False

    @pytest.mark.asyncio
    @pytest.mark.parametrize('ttl_lessons, completed_lessons', [
        (1, 1),
        (1, 5),
        (5, 5),
        (2, 3),
        (5, 10)
    ])
    async def test_get_enrollment_progress_valid(
            self, client, create_course, test_default_user, create_enrollment,
            ttl_lessons, completed_lessons
    ):
        course = await create_course(total_lessons=ttl_lessons)
        await create_enrollment(course=course, user=test_default_user, completed_lessons=completed_lessons)
        response = await client.get(
            f'{self.API_PATH}/{course.id}/progress',
            headers={'X-User-Id': str(test_default_user.id), 'X-User-Role': 'user'}
        )
        assert response.status_code == 200

        expected_progress = round((completed_lessons / ttl_lessons) * 100)
        assert response.json() == expected_progress
