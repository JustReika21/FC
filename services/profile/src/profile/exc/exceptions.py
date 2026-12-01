class ProfileException(Exception):
    pass


class ProfileCreationError(ProfileException):
    pass


class ProfileNotFoundError(ProfileException):
    pass
