import asyncio

import click

from campaign.service import CampaignService
from post.enums import Platform
from post.service.analytics.collector import PostAnalyticsCollector
from post.service.analytics.service import PostAnalyticsService
from post.service.post import PostService
from socialmedia.factory import get_tiktok_provider


@click.group()
def analytics() -> None:
    """Post analytics commands."""


@click.command(name="poller")
@click.option(
    "--interval",
    "interval_seconds",
    type=click.FloatRange(min=0, min_open=True),
    help=("Seconds between poll cycles"),
    required=True,
)
def post_analytics_poller(interval_seconds: float) -> None:
    """Periodically fetch tracked posts and store analytics snapshots."""
    campaign_service = CampaignService()
    platforms = {Platform.TIKTOK: get_tiktok_provider()}
    post_service = PostService(campaign_service, platforms)
    analytics_service = PostAnalyticsService(post_service, campaign_service)
    collector = PostAnalyticsCollector(
        post_service,
        analytics_service,
        platforms,
        interval_seconds=interval_seconds,
    )

    click.echo(
        f"Starting post analytics poller (interval: {interval_seconds:g}s). "
        "Press Ctrl+C to stop."
    )
    try:
        asyncio.run(collector.run())
    except KeyboardInterrupt:
        click.echo("Post analytics poller stopped.")


analytics.add_command(post_analytics_poller)
