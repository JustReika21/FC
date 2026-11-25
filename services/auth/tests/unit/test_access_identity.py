import time

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from platform_identity import Identity, authenticated_user


@pytest.fixture(scope='module')
def signing_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def client(tmp_path, monkeypatch, signing_key):
    public_key = signing_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    public_path = tmp_path / 'jwt-public.pem'
    public_path.write_bytes(public_key)
    monkeypatch.setenv('JWT_SIGNING_KID', 'current')
    monkeypatch.setenv('JWT_PUBLIC_KEY_FILE', str(public_path))
    app = FastAPI()

    @app.get('/')
    def whoami(user: Identity = Depends(authenticated_user)):
        return user

    return TestClient(app)


def claims():
    return {'sub': '17', 'role': 'user', 'type': 'access', 'exp': int(time.time()) + 60}


def test_signed_identity(client, signing_key):
    token = jwt.encode(claims(), signing_key, algorithm='RS256',
                       headers={'kid': 'current'})
    response = client.get('/', headers={'Authorization': f'Bearer {token}',
                                       'X-User-ID': '42', 'X-User-Role': 'admin'})
    assert response.status_code == 200
    assert response.json() == {'id': 17, 'role': 'user'}


@pytest.mark.parametrize(('field', 'value'), [
    ('exp', 1), ('exp', None), ('type', 'refresh'), ('role', None),
    ('role', 'teacher'), ('sub', '0'), ('sub', '-1'), ('sub', 'abc'),
])
def test_invalid_claims(client, signing_key, field, value):
    payload = claims()
    if value is None:
        del payload[field]
    else:
        payload[field] = value
    token = jwt.encode(payload, signing_key, algorithm='RS256', headers={'kid': 'current'})
    response = client.get('/', headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 401
    assert response.headers['www-authenticate'] == 'Bearer'


def test_key_and_algorithm_rejections(client, signing_key):
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    for token in (
        jwt.encode(claims(), signing_key, algorithm='RS256'),
        jwt.encode(claims(), other, algorithm='RS256', headers={'kid': 'current'}),
        jwt.encode(claims(), signing_key, algorithm='RS256', headers={'kid': 'retired'}),
        jwt.encode(claims(), signing_key, algorithm='RS512', headers={'kid': 'current'}),
    ):
        assert client.get('/', headers={'Authorization': f'Bearer {token}'}).status_code == 401
    assert client.get('/', headers={'X-User-ID': '1', 'X-User-Role': 'admin'}).status_code == 401
