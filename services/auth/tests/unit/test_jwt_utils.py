import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from auth.database.models import RoleNames, User
from auth.exc.exceptions import TokenExpired, InvalidToken
from auth.services import utils


@pytest.fixture(scope='module', autouse=True)
def jwt_keys(tmp_path_factory):
    directory = tmp_path_factory.mktemp('jwt')
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_path = directory / 'jwt-private.pem'
    public_path = directory / 'jwt-public.pem'
    private_path.write_bytes(private.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ))
    public_path.write_bytes(private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    ))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(utils.settings.auth_jwt, 'private_key_path', private_path)
        patch.setattr(utils.settings, 'jwt_signing_kid', 'test')
        patch.setenv('JWT_SIGNING_KID', 'test')
        patch.setenv('JWT_PUBLIC_KEY_FILE', str(public_path))
        utils._private_key.cache_clear()
        yield
        utils._private_key.cache_clear()


class TestUtils:
    BASE_USER_MODEL = User(id=1, email='test@example.com', password=b'12345', role=RoleNames.USER)
    def test_validate_token_type(self):
        payload = {'type': 'access'}

        result = utils.validate_token_type(payload, 'access')
        assert result is True

    @pytest.mark.parametrize('jwt_type', [
        'access', 'refresh'
    ])
    def test_encode_decode_jwt(self, jwt_type):
        payload = {
            'sub': '123',
            'email': 'test@example.com',
            'role': 'user',
            'type': jwt_type,
        }
        encoded = utils.encode_jwt(payload)
        decoded = utils.decode_jwt(encoded)

        assert decoded['sub'] == '123'
        assert decoded['email'] == 'test@example.com'
        assert decoded['type'] == jwt_type
        assert 'exp' in decoded

    def test_decode_jwt_expired_token(self):
        token = utils.encode_jwt(
            payload={'sub': '123', 'type': 'access'},
            expire_minutes=-1,
        )

        with pytest.raises(TokenExpired):
            utils.decode_jwt(token)

    def test_decode_jwt_invalid_token(self):
        with pytest.raises(InvalidToken):
            utils.decode_jwt('this-is-not-a-valid-jwt')

    def test_create_access_token(self):
        user = self.BASE_USER_MODEL
        token = utils.create_access_token(user)

        payload = utils.decode_jwt(token)

        assert payload['type'] == utils.ACCESS_TOKEN_TYPE
        assert payload['sub'] == str(user.id)
        assert 'exp' in payload

    def test_create_refresh_token(self):
        user = self.BASE_USER_MODEL
        token = utils.create_refresh_token(user)

        payload = utils.decode_jwt(token)

        assert payload['type'] == utils.REFRESH_TOKEN_TYPE
        assert payload['sub'] == str(user.id)
        assert 'exp' in payload

    def test_access_and_refresh_tokens_have_different_types(self):
        user = self.BASE_USER_MODEL
        access_token = utils.create_access_token(user)
        refresh_token = utils.create_refresh_token(user)

        access_payload = utils.decode_jwt(access_token)
        refresh_payload = utils.decode_jwt(refresh_token)

        assert access_payload['type'] == utils.ACCESS_TOKEN_TYPE
        assert refresh_payload['type'] == utils.REFRESH_TOKEN_TYPE

    def test_hash_password(self):
        password = '12345'

        hashed = utils.hash_password(password)

        assert isinstance(hashed, bytes)
        assert hashed != password.encode()

    def test_hash_password_can_be_validated(self):
        password = '12345'

        hashed = utils.hash_password(password)

        assert utils.validate_password(password, hashed) is True

    def test_validate_password_returns_false_for_wrong_password(self):
        password = 'correct_password'
        hashed = utils.hash_password(password)

        assert utils.validate_password('wrong_password', hashed) is False
