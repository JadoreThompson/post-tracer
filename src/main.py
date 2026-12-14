import click

from cli.post import post


@click.group()
def cli() -> None:
    """Media Manager command line interface."""


cli.add_command(post)


if __name__ == "__main__":
    cli()
