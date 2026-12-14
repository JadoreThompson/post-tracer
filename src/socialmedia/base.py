from abc import ABC, abstractmethod

from socialmedia.schema import SocialMediaPost


class SocialMedia(ABC):
    """Abstract interface implemented by every social media provider."""

    @abstractmethod
    async def get_post(self, url: str) -> SocialMediaPost:
        """Fetch the latest post information and metrics for a post URL."""
        raise NotImplementedError
