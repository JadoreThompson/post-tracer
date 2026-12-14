import asyncio

import click

from post.service.analytics import PostAnalyticsCollector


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
    collector = PostAnalyticsCollector(interval_seconds=interval_seconds)

    click.echo(
        f"Starting post analytics poller (interval: {interval_seconds:g}s). "
        "Press Ctrl+C to stop."
    )
    try:
        asyncio.run(collector.run_periodically())
    except KeyboardInterrupt:
        click.echo("Post analytics poller stopped.")


analytics.add_command(post_analytics_poller)
