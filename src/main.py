import click

from cli.post import post


@click.group()
def cli() -> None:
    """Post Tracer command line interface."""


cli.add_command(post)


if __name__ == "__main__":
    cli()
