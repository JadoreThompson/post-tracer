from datetime import datetime

from pydantic import BaseModel


class SocialMediaPost(BaseModel):
    """Normalized post data returned by a social media platform adapter."""

    external_id: str
    url: str
    author_username: str | None = None
    author_nickname: str | None = None
    caption: str | None = None
    uploaded_at: datetime | None = None
    duration_seconds: float | None = None
    thumbnail_url: str | None = None
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
