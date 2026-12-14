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


def test_poller_once_runs_single_collection_cycle(monkeypatch):
    FakeCollector.instances = []
    monkeypatch.setattr(
        "cli.analytics.PostAnalyticsCollector", FakeCollector
    )

    result = CliRunner().invoke(
        cli,
        ["post", "analytics", "poller", "--once", "--interval", "30"],
    )

    assert result.exit_code == 0
    assert "Collected snapshots for 3 post(s)." in result.output
    collector = FakeCollector.instances[0]
    assert collector.interval_seconds == 30
    assert collector.collect_calls == 1
    assert collector.periodic_calls == 0


def test_poller_uses_default_interval_when_not_provided(monkeypatch):
    FakeCollector.instances = []
    monkeypatch.setattr(
        "cli.analytics.PostAnalyticsCollector", FakeCollector
    )

    result = CliRunner().invoke(
        cli, ["post", "analytics", "poller", "--once"]
    )

    assert result.exit_code == 0
    assert FakeCollector.instances[0].interval_seconds > 0
