from unittest.mock import AsyncMock

import bcrypt
import pytest

from auth.dependencies import get_user_service
from auth.main import app
from auth.services.utils import validate_password
from auth.settings import settings


@pytest.fixture
def registration_service(monkeypatch):
    service = AsyncMock()
    monkeypatch.setitem(app.dependency_overrides, get_user_service, lambda: service)
    return service


@pytest.mark.asyncio
async def test_register_rejects_long_unicode_password_without_echo(client, registration_service):
    password = 'ч' * 37

    response = await client.post('/api/v1/auth/register', json={
        'email': 'reader@example.com', 'username': 'Ученица', 'password': password,
    })

    assert response.status_code == 422
    assert response.json()['detail'] == [{
        'loc': ['body', 'password'],
        'type': 'password_too_long',
        'msg': 'Пароль должен занимать не более 72 байт в кодировке UTF-8',
    }]
    assert password not in response.text
    registration_service.create_user.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_rejects_non_string_without_echo(client, registration_service):
    response = await client.post('/api/v1/auth/register', json={
        'email': 'reader@example.com', 'username': 'Ученица', 'password': ['example-password'],
    })

    assert response.status_code == 422
    assert response.json()['detail'][0]['type'] == 'string_type'
    assert 'example-password' not in response.text
    registration_service.create_user.assert_not_awaited()


@pytest.mark.asyncio
async def test_browser_origin_guard_rejects_other_origin(client, monkeypatch, registration_service):
    monkeypatch.setattr(settings, 'auth_public_origin', 'https://site.example.com')
    data = {'email': 'reader@example.com', 'username': 'Ученица', 'password': 'ч' * 36}

    denied = await client.post('/api/v1/auth/register', json=data, headers={'Origin': 'https://other.example.com'})
    allowed = await client.post('/api/v1/auth/register', json=data, headers={'Origin': 'https://site.example.com'})

    assert denied.status_code == 403
    assert allowed.status_code == 201
    registration_service.create_user.assert_awaited_once()


def test_login_accepts_password_from_legacy_bcrypt_hash():
    password = 'a' * 71 + 'ч'
    legacy_hash = bcrypt.hashpw(password.encode('utf-8')[:72], bcrypt.gensalt(rounds=4))

    assert validate_password(password, legacy_hash)
    assert not validate_password('b' + password[1:], legacy_hash)
