from __future__ import annotations

import importlib.metadata
import re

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


def test_click_is_a_declared_dependency() -> None:
    """errors.py imports click directly, so it must be declared — not inherited.

    typer >=0.26 vendors click and dropped it as a dependency. Relying on it
    transitively meant `uv tool install .` (which resolves fresh, ignoring
    uv.lock) produced an `hc` that died on `import click`.
    """
    requires = importlib.metadata.requires("hc-cli") or []
    names = {m.group(0).lower() for req in requires if (m := re.match(r"[A-Za-z0-9._-]+", req))}
    assert "click" in names, requires
