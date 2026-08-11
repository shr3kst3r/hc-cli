"""Tests for the console-script entry point's error rendering.

`HcCliError` is a plain exception; `hc_cli.cli.run` is what turns it into a clean
message and an exit code. These tests exercise `run()` — in-process and in a real
subprocess — because `CliRunner.invoke(app, ...)` bypasses it entirely and would
stay green even if users were getting tracebacks.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import httpx
import respx

import hc_cli
from hc_cli.errors import HcCliError

from .conftest import EntrypointResult

Runner = Callable[[list[str]], EntrypointResult]

MISSING_KEY_MSG = "missing API key"


def _hermetic_env(**overrides: str) -> dict[str, str]:
    """A subprocess env with no real credentials and no real config file."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("HEALTHCHECKS_")}
    env["XDG_CONFIG_HOME"] = "/nonexistent-xdg"
    env["HOME"] = "/nonexistent-home"
    env["COLUMNS"] = "200"
    env["NO_COLOR"] = "1"
    # The subprocess is a plain `python -m`, not `uv run`, so make the package importable
    # regardless of whether the test venv has hc-cli installed.
    env["PYTHONPATH"] = str(Path(hc_cli.__file__).parents[1])
    env.update(overrides)
    return env


def _hc(*args: str, **env_overrides: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "hc_cli", *args],
        capture_output=True,
        text=True,
        env=_hermetic_env(**env_overrides),
        timeout=60,
    )


# --- in-process: run() renders the message ---------------------------------------


def test_missing_api_key_renders_message(
    run_entrypoint: Runner, monkeypatch, tmp_path: Path
) -> None:
    """The ConfigError from `Settings.require_api_key` reaches the user as text."""
    monkeypatch.delenv("HEALTHCHECKS_API_KEY", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "nonexistent"))

    result = run_entrypoint(["checks", "list"])

    assert result.exit_code == 1
    assert MISSING_KEY_MSG in result.stderr
    assert "Traceback" not in result.output


def test_api_error_renders_message(run_entrypoint: Runner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(return_value=httpx.Response(401, text="nope"))
        result = run_entrypoint(["checks", "list"])

    assert result.exit_code == 1
    assert "401" in result.stderr
    assert "nope" in result.stderr
    assert "Traceback" not in result.output


def test_transport_error_renders_message(run_entrypoint: Runner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(
            side_effect=httpx.ConnectError("connection refused", request=None)
        )
        result = run_entrypoint(["checks", "list"])

    assert result.exit_code == 1
    assert "network error" in result.stderr
    assert "Traceback" not in result.output


def test_ping_transport_error_renders_message(
    run_entrypoint: Runner, cli_env: dict[str, str]
) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_PING_URL"]) as router:
        router.get("/abc").mock(side_effect=httpx.ConnectError("nope", request=None))
        result = run_entrypoint(["ping", "abc"])

    assert result.exit_code == 1
    assert "network error" in result.stderr
    assert "Traceback" not in result.output


def test_error_message_is_not_parsed_as_rich_markup(
    run_entrypoint: Runner, cli_env: dict[str, str]
) -> None:
    """API bodies can contain square brackets; they must survive verbatim."""
    body = "[not-a-style] rejected"
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(return_value=httpx.Response(400, text=body))
        result = run_entrypoint(["checks", "list"])

    assert result.exit_code == 1
    assert body in result.stderr


def test_custom_exit_code_is_honored(
    run_entrypoint: Runner, cli_env: dict[str, str], monkeypatch
) -> None:
    """`exit_code` on the exception drives SystemExit, not a hardcoded 1."""

    class Boom(HcCliError):
        exit_code = 7

    def explode(*_args: object, **_kwargs: object) -> None:
        raise Boom("boom happened")

    monkeypatch.setattr("hc_cli.commands.checks.HealthchecksClient", explode)
    result = run_entrypoint(["checks", "list"])

    assert result.exit_code == 7
    assert "boom happened" in result.stderr


def test_successful_command_is_unaffected(run_entrypoint: Runner, cli_env: dict[str, str]) -> None:
    """The try/except around app() must not swallow or alter the happy path."""
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(
            return_value=httpx.Response(200, json={"checks": [], "requests": []})
        )
        result = run_entrypoint(["checks", "list"])

    assert result.exit_code == 0, result.output
    assert "Checks (0)" in result.stdout


# --- subprocess: the real process, the real interpreter exit ----------------------


def test_subprocess_help_succeeds() -> None:
    proc = _hc("--help")
    assert proc.returncode == 0, proc.stderr
    assert "checks" in proc.stdout


def test_subprocess_missing_api_key_is_clean() -> None:
    """The regression this whole change exists for, checked end to end.

    A real interpreter, a real uncaught-exception path: if `run()` stopped handling
    `HcCliError`, typer's excepthook would print a rich traceback here.
    """
    proc = _hc("checks", "list")
    assert proc.returncode == 1
    assert MISSING_KEY_MSG in proc.stderr
    assert "Traceback" not in proc.stderr + proc.stdout
    assert "ConfigError" not in proc.stderr + proc.stdout


def test_subprocess_transport_error_is_clean() -> None:
    """Port 1 on loopback refuses immediately — no network access needed."""
    proc = _hc(
        "checks",
        "list",
        HEALTHCHECKS_API_KEY="test-key",
        HEALTHCHECKS_API_URL="http://127.0.0.1:1",
    )
    assert proc.returncode == 1
    assert "network error" in proc.stderr
    assert "Traceback" not in proc.stderr + proc.stdout


def test_subprocess_usage_error_still_handled_by_typer() -> None:
    """Typer's own errors must keep rendering — we only intercept HcCliError."""
    proc = _hc("checks", "list", "--nope")
    assert proc.returncode != 0
    assert "Traceback" not in proc.stderr + proc.stdout
    assert "--nope" in proc.stderr + proc.stdout
