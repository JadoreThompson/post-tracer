from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated
from urllib.parse import urlparse

from pydantic import AfterValidator, BaseModel, StringConstraints

from .enums import Platform, PostStatus
from .exc import UnsupportedPlatformException
from .model import Post, PostSnapshot
from .util import detect_platform


def _validate_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("url must be an absolute http(s) URL")
    try:
        detect_platform(url)
    except UnsupportedPlatformException as exc:
        raise ValueError(str(exc)) from exc
    return url


PostUrl = Annotated[
    str,
    StringConstraints(min_length=1, max_length=2048, strip_whitespace=True),
    AfterValidator(_validate_url),
]


class PostCreate(BaseModel):
    campaign_id: uuid.UUID
    url: PostUrl


class PostUpdate(BaseModel):
    campaign_id: uuid.UUID | None = None
    url: PostUrl | None = None
    uploaded_at: datetime | None = None


class PostResponse(BaseModel):
    id: uuid.UUID
    campaign_id: uuid.UUID
    platform: Platform
    url: str
    status: PostStatus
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
            status=post.status,
            uploaded_at=post.uploaded_at,
            created_at=post.created_at,
            updated_at=post.updated_at,
        )


class PostMetrics(BaseModel):
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0


class PostUrlAnalyticsRequest(BaseModel):
    url: PostUrl


class PostUrlAnalyticsResponse(BaseModel):
    platform: Platform
    url: str
    uploaded_at: datetime | None = None
    metrics: PostMetrics


class PostSnapshotResponse(BaseModel):
    id: uuid.UUID
    post_id: uuid.UUID
    captured_at: datetime
    views: int
    likes: int
    comments: int
    shares: int
    saves: int

    @classmethod
    def from_model(cls, snapshot: PostSnapshot) -> "PostSnapshotResponse":
        return cls(
            id=snapshot.id,
            post_id=snapshot.post_id,
            captured_at=snapshot.captured_at,
            views=snapshot.views,
            likes=snapshot.likes,
            comments=snapshot.comments,
            shares=snapshot.shares,
            saves=snapshot.saves,
        )


class WindowAnalytics(BaseModel):
    window_hours: int
    target_at: datetime
    sampled_at: datetime | None = None
    metrics: PostMetrics | None = None
    delta: PostMetrics | None = None
    error_hours: float | None = None


class PostAnalyticsResponse(BaseModel):
    post_id: uuid.UUID
    campaign_id: uuid.UUID
    platform: Platform
    url: str
    status: PostStatus
    uploaded_at: datetime
    latest: PostSnapshotResponse | None = None
    timeline: list[PostSnapshotResponse]
    analytics_24h: WindowAnalytics
    analytics_48h: WindowAnalytics


class PostDashboardSummary(BaseModel):
    post_id: uuid.UUID
    campaign_id: uuid.UUID
    platform: Platform
    url: str
    status: PostStatus
    uploaded_at: datetime
    latest: PostSnapshotResponse | None = None
    analytics_24h: WindowAnalytics
    analytics_48h: WindowAnalytics


class DashboardResponse(BaseModel):
    campaign_id: uuid.UUID | None = None
    total_posts: int
    posts_with_metrics: int
    totals: PostMetrics
    metrics_24h: PostMetrics
    metrics_48h: PostMetrics
    posts: list[PostDashboardSummary]
