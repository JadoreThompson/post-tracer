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


def test_poller_help_documents_spread_option():
    result = CliRunner().invoke(cli, ["post", "analytics", "poller", "--help"])

    assert result.exit_code == 0
    assert "--spread" in result.output
    assert "600" in result.output


def test_poller_passes_spread_to_collector(monkeypatch):
    import cli.analytics as analytics_cli

    captured = {}

    class CapturingCollector:
        def __init__(self, *args, **kwargs):
            captured.update(kwargs)

        async def run(self) -> None:
            return None

    monkeypatch.setattr(analytics_cli, "PostAnalyticsCollector", CapturingCollector)
    monkeypatch.setattr(analytics_cli, "get_tiktok_provider", lambda: object())

    result = CliRunner().invoke(
        cli, ["post", "analytics", "poller", "--interval", "60", "--spread", "300"]
    )

    assert result.exit_code == 0, result.output
    assert captured == {"interval_seconds": 60, "spread_seconds": 300}
    assert "spread: 300s" in result.output


def test_poller_rejects_negative_spread():
    result = CliRunner().invoke(
        cli, ["post", "analytics", "poller", "--interval", "60", "--spread", "-1"]
    )

    assert result.exit_code != 0