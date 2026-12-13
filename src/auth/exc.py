class AuthException(Exception):
    """Base class for all authentication exceptions."""

    pass


class TikTokAuthException(AuthException):
    """Exception raised for TikTok authentication errors."""

    pass
