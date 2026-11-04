import pytest

from auth.database.models import User
from auth.exc.exceptions import TokenExpired, InvalidToken
from auth.services import utils


class TestUtils:
    BASE_USER_MODEL = User(id=1, name='test', password=b'12345')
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
            'name': 'test',
            'type': jwt_type,
        }
        encoded = utils.encode_jwt(payload)
        decoded = utils.decode_jwt(encoded)

        assert decoded['sub'] == '123'
        assert decoded['name'] == 'test'
        assert decoded['type'] == jwt_type
        assert 'exp' in decoded

    def test_decode_jwt_expired_token(self):
        token = utils.encode_jwt(
            payload={'sub': '123'},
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
