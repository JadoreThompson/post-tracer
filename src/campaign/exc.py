from fastapi import HTTPException, status

from core.exception import ExceptionHandler


class CampaignException(Exception):
    """Base class for all campaign exceptions."""

    pass


class CampaignNotFoundException(CampaignException):
    """Exception raised when a campaign cannot be found."""

    def __init__(self):
        super().__init__("Campaign not found")


class CampaignExceptionHandler(ExceptionHandler):
    exceptions = {
        CampaignNotFoundException: HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found",
        ),
    }
