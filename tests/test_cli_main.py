from __future__ import annotations

from typer.testing import CliRunner

from hc_cli import __version__
from hc_cli.cli import app


def test_version_flag(cli_runner: CliRunner) -> None:
    result = cli_runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_help_lists_all_commands(cli_runner: CliRunner) -> None:
    result = cli_runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for cmd in ("checks", "pings", "flips", "channels", "badges", "status", "ping"):
        assert cmd in result.output


def test_run_entrypoint_exists() -> None:
    """Sanity check: the console-script target is importable and callable."""
    from hc_cli.cli import run

    assert callable(run)
