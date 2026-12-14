import click

from cli.analytics import analytics


@click.group()
def post() -> None:
    """Post management commands."""


post.add_command(analytics)
