from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator


class ProfileBase(BaseModel):
    pass


class ProfileRead(ProfileBase):
    username: str
    bio: str | None

    model_config = ConfigDict(from_attributes=True)


class ProfileUpdateRequest(ProfileBase):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=64)] | None = None
    bio: Annotated[str, StringConstraints(max_length=128)] | None = None

    model_config = ConfigDict(extra='forbid')

    @model_validator(mode='after')
    def validate_update_fields(self):
        if not self.model_fields_set:
            raise ValueError('Укажите хотя бы одно поле для обновления')
        if 'username' in self.model_fields_set and self.username is None:
            raise ValueError('Имя пользователя не может быть null')
        return self


class UserCreated(ProfileBase):
    user_id: int
    username: str


class CurrentUser(ProfileBase):
    id: int
    role: str = 'user'
