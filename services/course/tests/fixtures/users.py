import pytest
from course.schemas.schemas import CurrentUser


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
