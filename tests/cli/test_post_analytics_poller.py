from click.testing import CliRunner

from main import cli


class FakeCollector:
    instances: list["FakeCollector"] = []

    def __init__(self, interval_seconds: float):
        self.interval_seconds = interval_seconds
        self.collect_calls = 0
        self.periodic_calls = 0
        FakeCollector.instances.append(self)

    async def collect_once(self) -> int:
        self.collect_calls += 1
        return 3

    async def run_periodically(self) -> None:
        self.periodic_calls += 1


def test_cli_registers_nested_post_analytics_poller_command():
    runner = CliRunner()

    root_help = runner.invoke(cli, ["--help"])
    post_help = runner.invoke(cli, ["post", "--help"])
    analytics_help = runner.invoke(cli, ["post", "analytics", "--help"])

    assert root_help.exit_code == 0
    assert "post" in root_help.output
    assert post_help.exit_code == 0
    assert "analytics" in post_help.output
    assert analytics_help.exit_code == 0
    assert "poller" in analytics_help.output
