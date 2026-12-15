from __future__ import annotations

import asyncio
import logging
import uuid
from collections import defaultdict
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from campaign.service import CampaignService
from core.db.session import get_db_session
from lib.util import get_datetime
from socialmedia.base import SocialMedia
from socialmedia.tiktok import TikTok

from post.enums import Platform
from post.model import PostSnapshot
from post.schema import (
    DashboardResponse,
    PostAnalyticsResponse,
    PostDashboardSummary,
    PostMetrics,
    PostResponse,
    PostSnapshotResponse,
    PostUrlAnalyticsResponse,
    WindowAnalytics,
)
from post.service.post import PostService
from post.util import detect_platform

logger = logging.getLogger(__name__)

DEFAULT_WINDOW_TOLERANCE = timedelta(hours=12)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _metrics_from_snapshot(snapshot: PostSnapshotResponse) -> PostMetrics:
    return PostMetrics(
        views=snapshot.views,
        likes=snapshot.likes,
        comments=snapshot.comments,
        shares=snapshot.shares,
        saves=snapshot.saves,
    )


def _sum_metrics(items: list[PostMetrics]) -> PostMetrics:
    return PostMetrics(
        views=sum(item.views for item in items),
        likes=sum(item.likes for item in items),
        comments=sum(item.comments for item in items),
        shares=sum(item.shares for item in items),
        saves=sum(item.saves for item in items),
    )


def _metrics_delta(current: PostMetrics, baseline: PostMetrics) -> PostMetrics:
    return PostMetrics(
        views=current.views - baseline.views,
        likes=current.likes - baseline.likes,
        comments=current.comments - baseline.comments,
        shares=current.shares - baseline.shares,
        saves=current.saves - baseline.saves,
    )


def _find_snapshot_near(
    snapshots: list[PostSnapshotResponse],
    target: datetime,
    tolerance: timedelta,
) -> PostSnapshotResponse | None:
    candidates: list[tuple[timedelta, datetime, PostSnapshotResponse]] = []
    for snapshot in snapshots:
        captured_at = _as_utc(snapshot.captured_at)
        distance = abs(captured_at - target)
        if distance <= tolerance:
            candidates.append((distance, captured_at, snapshot))

    if not candidates:
        return None

    return min(candidates, key=lambda item: (item[0], item[1]))[2]


def _first_snapshot_before(
    snapshots: list[PostSnapshotResponse],
    snapshot: PostSnapshotResponse,
) -> PostSnapshotResponse | None:
    target = _as_utc(snapshot.captured_at)
    for candidate in snapshots:
        if _as_utc(candidate.captured_at) < target:
            return candidate
    return None


def _window_analytics(
    window_hours: int,
    target: datetime,
    sampled: PostSnapshotResponse | None,
    baseline: PostSnapshotResponse | None,
) -> WindowAnalytics:
    if sampled is None:
        return WindowAnalytics(
            window_hours=window_hours,
            target_at=target,
        )

    metrics = _metrics_from_snapshot(sampled)
    delta = None
    if baseline is not None:
        delta = _metrics_delta(metrics, _metrics_from_snapshot(baseline))

    error_hours = abs((_as_utc(sampled.captured_at) - target).total_seconds()) / 3600
    return WindowAnalytics(
        window_hours=window_hours,
        target_at=target,
        sampled_at=sampled.captured_at,
        metrics=metrics,
        delta=delta,
        error_hours=error_hours,
    )


def _build_windows(
    post: PostResponse,
    snapshots: list[PostSnapshotResponse],
    tolerance: timedelta,
) -> tuple[WindowAnalytics, WindowAnalytics]:
    uploaded_at = _as_utc(post.uploaded_at)
    target_24h = uploaded_at + timedelta(hours=24)
    target_48h = uploaded_at + timedelta(hours=48)

    sampled_24h = _find_snapshot_near(snapshots, target_24h, tolerance)
    sampled_48h = _find_snapshot_near(snapshots, target_48h, tolerance)

    baseline_24h = (
        _first_snapshot_before(snapshots, sampled_24h)
        if sampled_24h is not None
        else None
    )

    baseline_48h = None
    if sampled_48h is not None:
        if sampled_24h is not None and _as_utc(sampled_24h.captured_at) < _as_utc(
            sampled_48h.captured_at
        ):
            baseline_48h = sampled_24h
        else:
            baseline_48h = _first_snapshot_before(snapshots, sampled_48h)

    return (
        _window_analytics(24, target_24h, sampled_24h, baseline_24h),
        _window_analytics(48, target_48h, sampled_48h, baseline_48h),
    )


class PostAnalyticsService:
    """Records post metric snapshots and computes analytics/dashboards."""

    def __init__(
        self,
        post_service: PostService | None = None,
        campaign_service: CampaignService | None = None,
        *,
        window_tolerance: timedelta = DEFAULT_WINDOW_TOLERANCE,
    ):
        self.post_service = post_service or PostService()
        self.campaign_service = campaign_service or CampaignService()
        self.window_tolerance = window_tolerance

    async def record_snapshot(
        self,
        post_id: uuid.UUID,
        metrics: PostMetrics,
        db_sess: AsyncSession,
        *,
        captured_at: datetime | None = None,
    ) -> PostSnapshotResponse:
        await self.post_service.get(post_id, db_sess)

        snapshot = PostSnapshot(
            post_id=post_id,
            captured_at=captured_at or get_datetime(),
            views=metrics.views,
            likes=metrics.likes,
            comments=metrics.comments,
            shares=metrics.shares,
            saves=metrics.saves,
        )
        db_sess.add(snapshot)
        await db_sess.flush()
        await db_sess.refresh(snapshot)
        return PostSnapshotResponse.from_model(snapshot)

    async def _get_snapshots(
        self,
        post_id: uuid.UUID,
        db_sess: AsyncSession,
        *,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[PostSnapshotResponse]:
        query = select(PostSnapshot).where(PostSnapshot.post_id == post_id)
        if start is not None:
            query = query.where(PostSnapshot.captured_at >= start)
        if end is not None:
            query = query.where(PostSnapshot.captured_at <= end)

        result = await db_sess.execute(
            query.order_by(PostSnapshot.captured_at, PostSnapshot.id)
        )
        return [
            PostSnapshotResponse.from_model(snapshot)
            for snapshot in result.scalars().all()
        ]

    async def _get_snapshots_for_posts(
        self,
        post_ids: list[uuid.UUID],
        db_sess: AsyncSession,
    ) -> dict[uuid.UUID, list[PostSnapshotResponse]]:
        grouped: dict[uuid.UUID, list[PostSnapshotResponse]] = defaultdict(list)
        if not post_ids:
            return grouped

        result = await db_sess.execute(
            select(PostSnapshot)
            .where(PostSnapshot.post_id.in_(post_ids))
            .order_by(
                PostSnapshot.post_id,
                PostSnapshot.captured_at,
                PostSnapshot.id,
            )
        )
        for snapshot in result.scalars().all():
            grouped[snapshot.post_id].append(PostSnapshotResponse.from_model(snapshot))
        return grouped

    async def fetch_url_analytics(self, url: str) -> PostUrlAnalyticsResponse:
        """Fetch current metrics for a post URL without persisting anything."""
        platform = detect_platform(url)
        fetched = await self.post_service.fetch_post_by_url(url)
        return PostUrlAnalyticsResponse(
            platform=platform,
            url=url,
            uploaded_at=fetched.uploaded_at,
            metrics=PostMetrics(
                views=fetched.views,
                likes=fetched.likes,
                comments=fetched.comments,
                shares=fetched.shares,
                saves=fetched.saves,
            ),
        )

    async def get_post_analytics(
        self,
        post_id: uuid.UUID,
        db_sess: AsyncSession,
    ) -> PostAnalyticsResponse:
        post = await self.post_service.get(post_id, db_sess)
        snapshots = await self._get_snapshots(post.id, db_sess)
        analytics_24h, analytics_48h = _build_windows(
            post, snapshots, self.window_tolerance
        )

        return PostAnalyticsResponse(
            post_id=post.id,
            campaign_id=post.campaign_id,
            platform=post.platform,
            url=post.url,
            uploaded_at=post.uploaded_at,
            latest=snapshots[-1] if snapshots else None,
            timeline=snapshots,
            analytics_24h=analytics_24h,
            analytics_48h=analytics_48h,
        )

    async def get_dashboard(
        self,
        db_sess: AsyncSession,
        *,
        campaign_id: uuid.UUID | None = None,
    ) -> DashboardResponse:
        if campaign_id is not None:
            await self.campaign_service.get(campaign_id, db_sess)

        posts = await self.post_service.list_all(db_sess, campaign_id=campaign_id)
        snapshots_by_post = await self._get_snapshots_for_posts(
            [post.id for post in posts], db_sess
        )

        latest_metrics: list[PostMetrics] = []
        metrics_24h: list[PostMetrics] = []
        metrics_48h: list[PostMetrics] = []
        summaries: list[PostDashboardSummary] = []
        posts_with_metrics = 0

        for post in posts:
            snapshots = snapshots_by_post.get(post.id, [])
            latest = snapshots[-1] if snapshots else None
            analytics_24h, analytics_48h = _build_windows(
                post, snapshots, self.window_tolerance
            )

            if latest is not None:
                latest_metrics.append(_metrics_from_snapshot(latest))
                posts_with_metrics += 1
            if analytics_24h.metrics is not None:
                metrics_24h.append(analytics_24h.metrics)
            if analytics_48h.metrics is not None:
                metrics_48h.append(analytics_48h.metrics)

            summaries.append(
                PostDashboardSummary(
                    post_id=post.id,
                    campaign_id=post.campaign_id,
                    platform=post.platform,
                    url=post.url,
                    uploaded_at=post.uploaded_at,
                    latest=latest,
                    analytics_24h=analytics_24h,
                    analytics_48h=analytics_48h,
                )
            )

        return DashboardResponse(
            campaign_id=campaign_id,
            total_posts=len(posts),
            posts_with_metrics=posts_with_metrics,
            totals=_sum_metrics(latest_metrics),
            metrics_24h=_sum_metrics(metrics_24h),
            metrics_48h=_sum_metrics(metrics_48h),
            posts=summaries,
        )


class PostAnalyticsCollector:
    """Periodically fetches tracked posts and stores metric snapshots."""

    def __init__(
        self,
        post_service: PostService | None = None,
        analytics_service: PostAnalyticsService | None = None,
        platforms: Mapping[Platform, SocialMedia] | None = None,
        *,
        interval_seconds: float = 3600,
    ):
        self.post_service = post_service or PostService()
        self.analytics_service = analytics_service or PostAnalyticsService(
            self.post_service
        )
        self.platforms = (
            dict(platforms) if platforms is not None else {Platform.TIKTOK: TikTok()}
        )
        self.interval_seconds = interval_seconds
        self._logger = logging.getLogger(self.__class__.__name__)

    async def fetch_analytics(self) -> int:
        async with get_db_session() as db_sess:
            posts = await self.post_service.list_all(db_sess)

        collected = 0
        for post in posts:
            adapter = self.platforms.get(post.platform)
            if adapter is None:
                self._logger.debug(
                    "No analytics provider configured for platform %s",
                    post.platform,
                )
                continue

            try:
                fetched = await adapter.get_post(post.url)
                metrics = PostMetrics(
                    views=fetched.views,
                    likes=fetched.likes,
                    comments=fetched.comments,
                    shares=fetched.shares,
                    saves=fetched.saves,
                )
                async with get_db_session() as db_sess:
                    await self.analytics_service.record_snapshot(
                        post.id, metrics, db_sess
                    )
                collected += 1
            except Exception:
                self._logger.exception(
                    "Failed to collect analytics for post %s (%s)",
                    post.id,
                    post.url,
                )

        return collected

    async def run(
        self,
        stop_event: asyncio.Event | None = None,
    ) -> None:
        while stop_event is None or not stop_event.is_set():
            try:
                await self.fetch_analytics()
            except Exception:
                self._logger.exception("Analytics collection cycle failed")

            if stop_event is None:
                await asyncio.sleep(self.interval_seconds)
            else:
                try:
                    await asyncio.wait_for(
                        stop_event.wait(), timeout=self.interval_seconds
                    )
                    return
                except TimeoutError:
                    continue
