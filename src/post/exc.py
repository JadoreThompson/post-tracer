from fastapi import HTTPException, status

from core.exception import ExceptionHandler


class PostException(Exception):
    """Base class for all post exceptions."""

    pass


class PostNotFoundException(PostException):
    """Exception raised when a post cannot be found."""

    def __init__(self, message: str = "Post not found"):
        super().__init__(message)


class PostAlreadyExistsException(PostException):
    """Exception raised when a post URL is already tracked."""

    def __init__(self):
        super().__init__("Post already exists")


class UnsupportedPlatformException(PostException):
    """Exception raised when a post URL does not match any supported platform."""

    def __init__(self, supported_platforms: str | None = None):
        self.supported_platforms = supported_platforms
        message = "Unsupported platform URL"
        if supported_platforms:
            message = f"{message}. Supported platforms: {supported_platforms}"
        super().__init__(message)


class PostExceptionHandler(ExceptionHandler):
    exceptions = {
        PostNotFoundException: HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        ),
        PostAlreadyExistsException: HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Post already exists",
        ),
        UnsupportedPlatformException: HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Unsupported platform URL",
        ),
    }
