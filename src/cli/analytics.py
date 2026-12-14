import asyncio
import logging

import click

from config import ANALYTICS_POLL_INTERVAL_SECONDS
from post.service.analytics import PostAnalyticsCollector


@click.group()
def analytics() -> None:
    """Post analytics commands."""


@click.command(name="poller")
@click.option(
    "--interval",
    "interval_seconds",
    type=click.FloatRange(min=0, min_open=True),
    default=None,
    help=(
        "Seconds between poll cycles. Defaults to "
        "ANALYTICS_POLL_INTERVAL_SECONDS."
    ),
)
@click.option(
    "--once",
    is_flag=True,
    help="Run a single collection cycle and exit.",
)
def post_analytics_poller(
    interval_seconds: float | None,
    once: bool,
) -> None:
    """Periodically fetch tracked posts and store analytics snapshots."""

    interval = (
        interval_seconds
        if interval_seconds is not None
        else ANALYTICS_POLL_INTERVAL_SECONDS
    )
    collector = PostAnalyticsCollector(interval_seconds=interval)

    if once:
        collected = asyncio.run(collector.collect_once())
        click.echo(f"Collected snapshots for {collected} post(s).")
        return

    click.echo(
        f"Starting post analytics poller (interval: {interval:g}s). "
        "Press Ctrl+C to stop."
    )
    try:
        asyncio.run(collector.run_periodically())
    except KeyboardInterrupt:
        click.echo("Post analytics poller stopped.")


analytics.add_command(post_analytics_poller)
