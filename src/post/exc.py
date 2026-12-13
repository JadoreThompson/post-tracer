from fastapi import HTTPException, status

from core.exception import ExceptionHandler


class PostException(Exception):
    """Base class for all post exceptions."""

    pass


class PostNotFoundException(PostException):
    """Exception raised when a post cannot be found."""

    def __init__(self):
        super().__init__("Post not found")


class PostAlreadyExistsException(PostException):
    """Exception raised when a post URL is already tracked."""

    def __init__(self):
        super().__init__("Post already exists")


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
    }
