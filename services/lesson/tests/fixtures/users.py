import pytest
from lesson.schemas.schemas import CurrentUser


@pytest.fixture
def test_default_user() -> CurrentUser:
    return CurrentUser(
        id=1,
        role='user',
    )


@pytest.fixture
def test_admin_user() -> CurrentUser:
    return CurrentUser(
        id=2,
        role='admin',
    )


@pytest.fixture
def test_second_user() -> CurrentUser:
    return CurrentUser(
        id=3,
        role='user',
    )

