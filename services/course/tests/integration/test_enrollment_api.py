import pytest

from course.dependencies import get_current_user
from course.main import app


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
    async def test_get_user_enrollments_returns_paginated_courses(
            self, client, create_course, create_enrollment, test_default_user, test_admin_user
    ):
        other_course = await create_course()
        await create_enrollment(course=other_course, user=test_admin_user)
        courses = []
        for index in range(11):
            course = await create_course(
                title=f'Курс {index}',
                total_lessons=3 if index < 10 else 0,
            )
            await create_enrollment(
                course=course,
                user=test_default_user,
                completed_lessons=1 if index < 10 else 0,
            )
            courses.append(course)

        url = f'{self.API_PATH}/{test_default_user.id}'
        response = await client.get(url)
        assert response.status_code == 200
        data = response.json()
        assert (data['total'], data['page'], data['limit'], data['pages']) == (11, 1, 10, 2)
        assert [course['id'] for course in data['courses']] == [course.id for course in courses[:10]]
        first_course = data['courses'][0]
        assert first_course['title'] == courses[0].title
        assert first_course['total_lessons'] == 3
        assert first_course['lessons_completed'] == 1
        assert first_course['cover'].startswith('data:image/jpeg;base64,')

        response = await client.get(url, params={'page': 2})
        assert response.status_code == 200
        data = response.json()
        assert data['page'] == 2
        last_course, = data['courses']
        assert last_course['id'] == courses[-1].id
        assert last_course['total_lessons'] == 0
        assert last_course['lessons_completed'] == 0

        response = await client.get(url, params={'page': 3})
        assert response.status_code == 200
        assert response.json() == {'courses': [], 'total': 11, 'page': 3, 'limit': 10, 'pages': 2}

        response = await client.get(url, params={'page': 10 ** 20})
        assert response.status_code == 200
        assert response.json()['courses'] == []

    @pytest.mark.asyncio
    async def test_get_user_enrollments_rejects_another_user(self, client, test_admin_user):
        response = await client.get(f'{self.API_PATH}/{test_admin_user.id}')
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_user_enrollments_requires_jwt(self, client, test_default_user, monkeypatch):
        monkeypatch.delitem(app.dependency_overrides, get_current_user)

        response = await client.get(f'{self.API_PATH}/{test_default_user.id}')
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_user_enrollments_rejects_invalid_page(self, client, test_default_user):
        response = await client.get(f'{self.API_PATH}/{test_default_user.id}', params={'page': 0})
        assert response.status_code == 422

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
