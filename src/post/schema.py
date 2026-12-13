from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated
from urllib.parse import urlparse

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from .enums import Platform
from .model import Post


def _validate_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("url must be an absolute http(s) URL")
    return url


PostUrl = Annotated[
    str,
    StringConstraints(min_length=1, max_length=2048, strip_whitespace=True),
    AfterValidator(_validate_url),
]


class PostCreate(BaseModel):
    campaign_id: uuid.UUID
    platform: Platform
    url: PostUrl
    uploaded_at: datetime = Field(...)


class PostUpdate(BaseModel):
    campaign_id: uuid.UUID | None = None
    platform: Platform | None = None
    url: PostUrl | None = None
    uploaded_at: datetime | None = None


class PostResponse(BaseModel):
    id: uuid.UUID
    campaign_id: uuid.UUID
    platform: Platform
    url: str
    uploaded_at: datetime
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, post: Post) -> "PostResponse":
        return cls(
            id=post.id,
            campaign_id=post.campaign_id,
            platform=post.platform,
            url=post.url,
            uploaded_at=post.uploaded_at,
            created_at=post.created_at,
            updated_at=post.updated_at,
        )
