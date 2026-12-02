class ProfileException(Exception):
    pass


class ProfileCreationError(ProfileException):
    pass


class ProfileNotFoundError(ProfileException):
    pass


class ProfileUpdateError(ProfileException):
    pass


class ProfileAccessDenied(ProfileException):
    pass
