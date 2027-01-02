from datetime import UTC, datetime, timedelta

import pytest

from core.db.session import get_db_session
from post.enums import Platform, PostStatus
from post.exc import PostNotFoundException
from post.schema import PostMetrics, PostUpdate
from post.service.analytics.collector import PostAnalyticsCollector
from post.service.analytics.service import PostAnalyticsService
from socialmedia.base import SocialMedia
from socialmedia.exc import SocialMediaRequestException
from socialmedia.schema import SocialMediaPost

from .util import seed_campaign


class FakeTikTok(SocialMedia):
    def __init__(self, post: SocialMediaPost | None = None, error: Exception | None = None):
        self.post = post
        self.error = error
        self.calls: list[str] = []

    async def get_post(self, url: str) -> SocialMediaPost:
        self.calls.append(url)
        if self.error is not None:
            raise self.error
        assert self.post is not None
        return self.post


async def _seed_post(post_service, campaign_service, **overrides):
    uploaded_at = overrides.pop("uploaded_at", None)
    campaign = await seed_campaign(campaign_service)
    from .util import make_post_create

    request = make_post_create(campaign.id, **overrides)
    async with get_db_session() as db_sess:
        post = await post_service.create(request, db_sess)
        if uploaded_at is not None:
            post = await post_service.update(
                post.id, PostUpdate(uploaded_at=uploaded_at), db_sess
            )
    return post


@pytest.mark.asyncio(loop_scope="session")
async def test_record_snapshot_persists_snapshot(post_service, campaign_service):
    post = await _seed_post(post_service, campaign_service)
    analytics = PostAnalyticsService(post_service, campaign_service)

    async with get_db_session() as db_sess:
        snapshot = await analytics.record_snapshot(
            post.id,
            PostMetrics(
                views=100,
                likes=10,
                comments=2,
                shares=1,
                saves=3,
            ),
            db_sess,
        )

    assert snapshot.post_id == post.id
    assert snapshot.views == 100
    assert snapshot.likes == 10
    assert snapshot.comments == 2
    assert snapshot.shares == 1
    assert snapshot.saves == 3


@pytest.mark.asyncio(loop_scope="session")
async def test_fetch_url_analytics_does_not_persist(post_service, campaign_service):
    url = "https://www.tiktok.com/@creator/video/2000000003"
    uploaded_at = datetime.now(UTC)
    post_service.platforms[Platform.TIKTOK] = FakeTikTok(
        SocialMediaPost(
            external_id="2000000003",
            url=url,
            uploaded_at=uploaded_at,
            views=321,
            likes=12,
            comments=3,
            shares=4,
            saves=5,
        )
    )
    analytics = PostAnalyticsService(post_service, campaign_service)

    result = await analytics.fetch_url_analytics(url)

    assert result.platform == Platform.TIKTOK
    assert result.url == url
    assert result.uploaded_at == uploaded_at
    assert result.metrics.views == 321
    assert result.metrics.likes == 12
    assert result.metrics.comments == 3
    assert result.metrics.shares == 4
    assert result.metrics.saves == 5


@pytest.mark.asyncio(loop_scope="session")
async def test_get_post_analytics_builds_timeline_and_windows(
    post_service, campaign_service
):
    uploaded_at = datetime.now(UTC) - timedelta(hours=50)
    post = await _seed_post(
        post_service,
        campaign_service,
        uploaded_at=uploaded_at,
    )
    analytics = PostAnalyticsService(post_service, campaign_service)

    async with get_db_session() as db_sess:
        await analytics.record_snapshot(
            post.id,
            PostMetrics(views=100, likes=10),
            db_sess,
            captured_at=uploaded_at,
        )
        await analytics.record_snapshot(
            post.id,
            PostMetrics(views=500, likes=50),
            db_sess,
            captured_at=uploaded_at + timedelta(hours=24),
        )
        await analytics.record_snapshot(
            post.id,
            PostMetrics(views=900, likes=90),
            db_sess,
            captured_at=uploaded_at + timedelta(hours=48),
        )

    async with get_db_session() as db_sess:
        result = await analytics.get_post_analytics(post.id, db_sess)

    assert len(result.timeline) == 3
    assert result.latest is not None
    assert result.latest.views == 900

    assert result.analytics_24h.metrics is not None
    assert result.analytics_24h.metrics.views == 500
    assert result.analytics_24h.delta is not None
    assert result.analytics_24h.delta.views == 400

    assert result.analytics_48h.metrics is not None
    assert result.analytics_48h.metrics.views == 900
    assert result.analytics_48h.delta is not None
    assert result.analytics_48h.delta.views == 400


@pytest.mark.asyncio(loop_scope="session")
async def test_get_post_analytics_returns_empty_windows_without_snapshots(
    post_service, campaign_service
):
    post = await _seed_post(post_service, campaign_service)
    analytics = PostAnalyticsService(post_service, campaign_service)

    async with get_db_session() as db_sess:
        result = await analytics.get_post_analytics(post.id, db_sess)

    assert result.latest is None
    assert result.timeline == []
    assert result.analytics_24h.metrics is None
    assert result.analytics_48h.metrics is None
    assert result.status == PostStatus.ACTIVE


@pytest.mark.asyncio(loop_scope="session")
async def test_dashboard_aggregates_posts_and_windows(post_service, campaign_service):
    uploaded_at = datetime.now(UTC) - timedelta(hours=50)
    first = await _seed_post(post_service, campaign_service, uploaded_at=uploaded_at)
    second = await _seed_post(post_service, campaign_service, uploaded_at=uploaded_at)
    analytics = PostAnalyticsService(post_service, campaign_service)

    async with get_db_session() as db_sess:
        await analytics.record_snapshot(
            first.id,
            PostMetrics(views=100),
            db_sess,
            captured_at=uploaded_at,
        )
        await analytics.record_snapshot(
            first.id,
            PostMetrics(views=500),
            db_sess,
            captured_at=uploaded_at + timedelta(hours=24),
        )
        await analytics.record_snapshot(
            first.id,
            PostMetrics(views=900),
            db_sess,
            captured_at=uploaded_at + timedelta(hours=48),
        )
        await analytics.record_snapshot(
            second.id,
            PostMetrics(views=200),
            db_sess,
            captured_at=uploaded_at + timedelta(hours=24),
        )

    async with get_db_session() as db_sess:
        dashboard = await analytics.get_dashboard(db_sess)

    assert dashboard.total_posts == 2
    assert dashboard.posts_with_metrics == 2
    assert dashboard.totals.views == 1100
    assert dashboard.metrics_24h.views == 700
    assert dashboard.metrics_48h.views == 900
    assert len(dashboard.posts) == 2
    assert all(post.status == PostStatus.ACTIVE for post in dashboard.posts)


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_fetches_posts_and_stores_snapshots(
    post_service, campaign_service
):
    post = await _seed_post(post_service, campaign_service)
    fake = FakeTikTok(
        SocialMediaPost(
            external_id="123",
            url=post.url,
            views=1234,
            likes=56,
            comments=7,
            shares=8,
            saves=9,
        )
    )
    analytics = PostAnalyticsService(post_service, campaign_service)
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=analytics,
        platforms={Platform.TIKTOK: fake},
    )

    collected = await collector.fetch_analytics()

    assert collected == 1
    assert fake.calls == [post.url]

    async with get_db_session() as db_sess:
        result = await analytics.get_post_analytics(post.id, db_sess)

    assert result.latest is not None
    assert result.latest.views == 1234
    assert result.latest.likes == 56
    assert result.latest.comments == 7
    assert result.latest.shares == 8
    assert result.latest.saves == 9
    assert result.status == PostStatus.ACTIVE


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_marks_post_not_found(
    post_service, campaign_service
):
    post = await _seed_post(post_service, campaign_service)
    fake = FakeTikTok(error=PostNotFoundException("Failed to find post"))
    analytics = PostAnalyticsService(post_service, campaign_service)
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=analytics,
        platforms={Platform.TIKTOK: fake},
    )

    collected = await collector.fetch_analytics()

    assert collected == 0
    assert fake.calls == [post.url]

    async with get_db_session() as db_sess:
        result = await analytics.get_post_analytics(post.id, db_sess)

    assert result.status == PostStatus.NOT_FOUND
    assert result.latest is None


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_recovers_post_status_after_not_found(
    post_service, campaign_service
):
    post = await _seed_post(post_service, campaign_service)
    analytics = PostAnalyticsService(post_service, campaign_service)

    async with get_db_session() as db_sess:
        await post_service.set_status(post.id, PostStatus.NOT_FOUND, db_sess)

    fake = FakeTikTok(
        SocialMediaPost(
            external_id="123",
            url=post.url,
            views=10,
            likes=2,
            comments=1,
            shares=0,
            saves=0,
        )
    )
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=analytics,
        platforms={Platform.TIKTOK: fake},
    )

    collected = await collector.fetch_analytics()

    assert collected == 1

    async with get_db_session() as db_sess:
        result = await analytics.get_post_analytics(post.id, db_sess)

    assert result.status == PostStatus.ACTIVE


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_marks_post_error_on_other_failures(
    post_service, campaign_service
):
    post = await _seed_post(post_service, campaign_service)
    fake = FakeTikTok(error=SocialMediaRequestException("provider unavailable"))
    analytics = PostAnalyticsService(post_service, campaign_service)
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=analytics,
        platforms={Platform.TIKTOK: fake},
    )

    collected = await collector.fetch_analytics()

    assert collected == 0

    async with get_db_session() as db_sess:
        result = await analytics.get_post_analytics(post.id, db_sess)

    assert result.status == PostStatus.ERROR
    assert result.latest is None


async def _disable_campaign_analytics(campaign_service, campaign_id, enabled=False):
    from campaign.schema import CampaignUpdate

    async with get_db_session() as db_sess:
        await campaign_service.update(
            campaign_id, CampaignUpdate(analytics_enabled=enabled), db_sess
        )


@pytest.mark.asyncio(loop_scope="session")
async def test_list_analytics_enabled_excludes_disabled_campaign_posts(
    post_service, campaign_service
):
    enabled_post = await _seed_post(post_service, campaign_service)
    disabled_post = await _seed_post(post_service, campaign_service)
    await _disable_campaign_analytics(campaign_service, disabled_post.campaign_id)

    async with get_db_session() as db_sess:
        posts = await post_service.list_analytics_enabled(db_sess)

    ids = [post.id for post in posts]
    assert enabled_post.id in ids
    assert disabled_post.id not in ids


@pytest.mark.asyncio(loop_scope="session")
async def test_list_analytics_enabled_returns_empty_when_all_disabled(
    post_service, campaign_service
):
    post = await _seed_post(post_service, campaign_service)
    await _disable_campaign_analytics(campaign_service, post.campaign_id)

    async with get_db_session() as db_sess:
        posts = await post_service.list_analytics_enabled(db_sess)

    assert posts == []


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_skips_posts_of_disabled_campaigns(
    post_service, campaign_service
):
    enabled_post = await _seed_post(post_service, campaign_service)
    disabled_post = await _seed_post(post_service, campaign_service)
    await _disable_campaign_analytics(campaign_service, disabled_post.campaign_id)

    async with get_db_session() as db_sess:
        await post_service.set_status(disabled_post.id, PostStatus.ERROR, db_sess)

    fake = FakeTikTok(
        SocialMediaPost(external_id="1", url="x", views=5, likes=1)
    )
    analytics = PostAnalyticsService(post_service, campaign_service)
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=analytics,
        platforms={Platform.TIKTOK: fake},
    )

    collected = await collector.fetch_analytics()

    assert collected == 1
    assert fake.calls == [enabled_post.url]

    async with get_db_session() as db_sess:
        skipped = await analytics.get_post_analytics(disabled_post.id, db_sess)
        polled = await analytics.get_post_analytics(enabled_post.id, db_sess)

    assert skipped.timeline == []
    assert skipped.status == PostStatus.ERROR
    assert polled.latest is not None
    assert polled.latest.views == 5


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_resumes_after_campaign_analytics_reenabled(
    post_service, campaign_service
):
    post = await _seed_post(post_service, campaign_service)
    await _disable_campaign_analytics(campaign_service, post.campaign_id)

    fake = FakeTikTok(SocialMediaPost(external_id="1", url=post.url, views=7))
    analytics = PostAnalyticsService(post_service, campaign_service)
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=analytics,
        platforms={Platform.TIKTOK: fake},
    )

    assert await collector.fetch_analytics() == 0
    assert fake.calls == []

    await _disable_campaign_analytics(campaign_service, post.campaign_id, enabled=True)

    assert await collector.fetch_analytics() == 1
    assert fake.calls == [post.url]

    async with get_db_session() as db_sess:
        result = await analytics.get_post_analytics(post.id, db_sess)

    assert len(result.timeline) == 1
    assert result.latest.views == 7


def _metrics_post(url: str = "x") -> SocialMediaPost:
    return SocialMediaPost(external_id="1", url=url, views=1)


@pytest.fixture
def recorded_sleeps(monkeypatch):
    import asyncio

    real_sleep = asyncio.sleep
    sleeps: list[float] = []

    async def fake_sleep(seconds, *args, **kwargs):
        sleeps.append(seconds)
        await real_sleep(0)

    monkeypatch.setattr(
        "post.service.analytics.collector.asyncio.sleep", fake_sleep
    )
    return sleeps


def test_collector_defaults_spread_to_ten_minutes(post_service, campaign_service):
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=PostAnalyticsService(post_service, campaign_service),
        platforms={},
    )

    assert collector.spread_seconds == 600


def test_collector_rejects_negative_spread(post_service, campaign_service):
    with pytest.raises(ValueError):
        PostAnalyticsCollector(
            post_service=post_service,
            analytics_service=PostAnalyticsService(post_service, campaign_service),
            platforms={},
            spread_seconds=-1,
        )


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_spreads_requests_across_window(
    post_service, campaign_service, recorded_sleeps
):
    posts = [await _seed_post(post_service, campaign_service) for _ in range(3)]
    fake = FakeTikTok(_metrics_post())
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=PostAnalyticsService(post_service, campaign_service),
        platforms={Platform.TIKTOK: fake},
        spread_seconds=30,
    )

    collected = await collector.fetch_analytics()

    assert collected == 3
    assert sorted(fake.calls) == sorted(post.url for post in posts)
    assert recorded_sleeps == [10, 10]


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_does_not_wait_for_single_post(
    post_service, campaign_service, recorded_sleeps
):
    await _seed_post(post_service, campaign_service)
    fake = FakeTikTok(_metrics_post())
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=PostAnalyticsService(post_service, campaign_service),
        platforms={Platform.TIKTOK: fake},
    )

    assert await collector.fetch_analytics() == 1
    assert recorded_sleeps == []


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_zero_spread_fires_without_waiting(
    post_service, campaign_service, recorded_sleeps
):
    for _ in range(2):
        await _seed_post(post_service, campaign_service)
    fake = FakeTikTok(_metrics_post())
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=PostAnalyticsService(post_service, campaign_service),
        platforms={Platform.TIKTOK: fake},
        spread_seconds=0,
    )

    assert await collector.fetch_analytics() == 2
    assert recorded_sleeps == []


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_spread_ignores_posts_without_provider(
    post_service, campaign_service, recorded_sleeps
):
    for _ in range(2):
        await _seed_post(post_service, campaign_service)
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=PostAnalyticsService(post_service, campaign_service),
        platforms={},
        spread_seconds=30,
    )

    assert await collector.fetch_analytics() == 0
    assert recorded_sleeps == []


@pytest.mark.asyncio(loop_scope="session")
async def test_collector_stops_spreading_when_stop_event_set(
    post_service, campaign_service
):
    import asyncio

    for _ in range(3):
        await _seed_post(post_service, campaign_service)
    stop_event = asyncio.Event()

    class StoppingTikTok(FakeTikTok):
        async def get_post(self, url: str) -> SocialMediaPost:
            stop_event.set()
            return await super().get_post(url)

    fake = StoppingTikTok(_metrics_post())
    collector = PostAnalyticsCollector(
        post_service=post_service,
        analytics_service=PostAnalyticsService(post_service, campaign_service),
        platforms={Platform.TIKTOK: fake},
        spread_seconds=600,
    )

    collected = await asyncio.wait_for(collector.fetch_analytics(stop_event), 5)

    assert collected == 1
    assert len(fake.calls) == 1