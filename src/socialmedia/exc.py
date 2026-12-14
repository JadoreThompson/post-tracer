class SocialMediaException(Exception):
    """Base exception for all social media provider errors."""

    pass


class SocialMediaRequestException(SocialMediaException):
    """Raised when a provider request fails."""

    pass


class SocialMediaResponseException(SocialMediaException):
    """Raised when a provider returns an invalid or empty response."""

    pass
