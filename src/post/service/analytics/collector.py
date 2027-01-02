from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import Mapping

from core.db.session import get_db_session
from post.enums import Platform, PostStatus
from post.exc import PostNotFoundException
from post.schema import PostMetrics
from post.service.analytics.service import PostAnalyticsService
from post.service.post import PostService
from socialmedia.base import SocialMedia


class PostAnalyticsCollector:
    """Periodically fetches tracked posts and stores metric snapshots.

    Requests within a cycle are spread evenly across ``spread_seconds`` so the
    platform providers (notably the TikTok scraper) are not hit with a burst of
    requests at the start of every interval.
    """

    def __init__(
        self,
        post_service: PostService,
        analytics_service: PostAnalyticsService,
        platforms: Mapping[Platform, SocialMedia],
        *,
        interval_seconds: float = 3600,
        spread_seconds: float = 600,
    ):
        if spread_seconds < 0:
            raise ValueError("spread_seconds must be non-negative")
        self.post_service = post_service
        self.analytics_service = analytics_service
        self.platforms = dict(platforms)
        self.interval_seconds = interval_seconds
        self.spread_seconds = spread_seconds
        self._logger = logging.getLogger(self.__class__.__name__)

    async def fetch_analytics(self, stop_event: asyncio.Event | None = None) -> int:
        async with get_db_session() as db_sess:
            posts = await self.post_service.list_analytics_enabled(db_sess)

        targets = []
        for post in posts:
            adapter = self.platforms.get(post.platform)
            if adapter is None:
                self._logger.debug(
                    "No analytics provider configured for platform %s",
                    post.platform,
                )
                continue
            targets.append((post, adapter))

        delay = self.spread_seconds / len(targets) if targets else 0
        collected = 0
        for index, (post, adapter) in enumerate(targets):
            if index > 0 and delay > 0 and await self._wait(delay, stop_event):
                break
            if await self._collect(post, adapter):
                collected += 1

        return collected

    async def _collect(self, post, adapter: SocialMedia) -> bool:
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
                await self.post_service.set_status(
                    post.id, PostStatus.ACTIVE, db_sess
                )
            return True
        except PostNotFoundException:
            self._logger.warning(
                "Post %s (%s) could not be found",
                post.id,
                post.url,
            )
            await self._set_status(post.id, PostStatus.NOT_FOUND)
        except Exception:
            self._logger.exception(
                "Failed to collect analytics for post %s (%s)",
                post.id,
                post.url,
            )
            await self._set_status(post.id, PostStatus.ERROR)
        return False

    async def _set_status(self, post_id: uuid.UUID, status: PostStatus) -> None:
        try:
            async with get_db_session() as db_sess:
                await self.post_service.set_status(post_id, status, db_sess)
        except Exception:
            self._logger.exception(
                "Failed to update status for post %s to %s",
                post_id,
                status.value,
            )

    @staticmethod
    async def _wait(seconds: float, stop_event: asyncio.Event | None) -> bool:
        """Sleep for ``seconds``; return True if ``stop_event`` was set meanwhile."""
        if stop_event is None:
            await asyncio.sleep(seconds)
            return False
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=seconds)
            return True
        except TimeoutError:
            return False

    async def run(
        self,
        stop_event: asyncio.Event | None = None,
    ) -> None:
        while stop_event is None or not stop_event.is_set():
            try:
                await self.fetch_analytics(stop_event)
            except Exception:
                self._logger.exception("Analytics collection cycle failed")

            if await self._wait(self.interval_seconds, stop_event):
                return