from pydantic import BaseModel, ConfigDict


class ProfileBase(BaseModel):
    pass


class ProfileRead(ProfileBase):
    username: str
    bio: str | None

    model_config = ConfigDict(from_attributes=True)


class UserCreated(ProfileBase):
    user_id: int
    username: str
