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
from socialmedia.factory import get_tiktok_provider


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
            dict(platforms) if platforms is not None else {Platform.TIKTOK: get_tiktok_provider()}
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
                    await self.post_service.set_status(
                        post.id, PostStatus.ACTIVE, db_sess
                    )
                collected += 1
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

        return collected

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
