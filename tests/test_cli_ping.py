from __future__ import annotations

from pathlib import Path

import httpx
import respx
from typer.testing import CliRunner

from hc_cli.cli import app
from hc_cli.errors import TransportError


def test_success_ping(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_PING_URL"]) as router:
        router.get("/abc").mock(return_value=httpx.Response(200, text="OK"))
        result = cli_runner.invoke(app, ["ping", "abc"])
    assert result.exit_code == 0, result.output
    assert "200" in result.output


def test_start_ping(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_PING_URL"]) as router:
        route = router.get("/abc/start").mock(return_value=httpx.Response(200))
        result = cli_runner.invoke(app, ["ping", "abc", "--start"])
    assert result.exit_code == 0, result.output
    assert route.called


def test_fail_ping(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_PING_URL"]) as router:
        route = router.get("/abc/fail").mock(return_value=httpx.Response(200))
        result = cli_runner.invoke(app, ["ping", "abc", "--fail"])
    assert result.exit_code == 0, result.output
    assert route.called


def test_exitcode_ping(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_PING_URL"]) as router:
        route = router.get("/abc/7").mock(return_value=httpx.Response(200))
        result = cli_runner.invoke(app, ["ping", "abc", "--exitcode", "7"])
    assert result.exit_code == 0, result.output
    assert route.called


def test_log_ping_with_body_file(
    cli_runner: CliRunner, cli_env: dict[str, str], tmp_path: Path
) -> None:
    body_file = tmp_path / "out.log"
    body_file.write_bytes(b"stderr contents\n")
    with respx.mock(base_url=cli_env["HEALTHCHECKS_PING_URL"]) as router:
        route = router.post("/abc/log").mock(return_value=httpx.Response(200))
        result = cli_runner.invoke(app, ["ping", "abc", "--log", "--body-file", str(body_file)])
    assert result.exit_code == 0, result.output
    sent = route.calls.last.request
    assert sent.method == "POST"
    assert sent.content == b"stderr contents\n"


def test_ping_with_rid(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    rid = "11111111-1111-1111-1111-111111111111"
    with respx.mock(base_url=cli_env["HEALTHCHECKS_PING_URL"]) as router:
        route = router.get("/abc/start").mock(return_value=httpx.Response(200))
        result = cli_runner.invoke(app, ["ping", "abc", "--start", "--rid", rid])
    assert result.exit_code == 0, result.output
    assert "rid=11111111" in str(route.calls.last.request.url)


def test_mutually_exclusive_modes(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    result = cli_runner.invoke(app, ["ping", "abc", "--start", "--fail"])
    assert result.exit_code != 0
    assert "choose at most one" in result.output


def test_body_and_body_file_mutually_exclusive(
    cli_runner: CliRunner, cli_env: dict[str, str], tmp_path: Path
) -> None:
    f = tmp_path / "x"
    f.write_text("y")
    result = cli_runner.invoke(app, ["ping", "abc", "--body", "x", "--body-file", str(f)])
    assert result.exit_code != 0
    assert "mutually exclusive" in result.output


def test_ping_works_without_api_key(cli_runner: CliRunner, monkeypatch) -> None:
    """Ping command must not require an API key."""
    monkeypatch.delenv("HEALTHCHECKS_API_KEY", raising=False)
    monkeypatch.setenv("HEALTHCHECKS_PING_URL", "https://ping.example.test")
    monkeypatch.setenv("XDG_CONFIG_HOME", "/nonexistent-xdg")
    with respx.mock(base_url="https://ping.example.test") as router:
        router.get("/abc").mock(return_value=httpx.Response(200))
        result = cli_runner.invoke(app, ["ping", "abc"])
    assert result.exit_code == 0, result.output


def test_body_file_missing_rejected_by_click(
    cli_runner: CliRunner, cli_env: dict[str, str]
) -> None:
    """typer's Path validation should reject a missing --body-file before any request fires."""
    result = cli_runner.invoke(app, ["ping", "abc", "--body-file", "/definitely/does/not/exist"])
    assert result.exit_code != 0
    # Click renders something like: "Invalid value for '--body-file': ...does not exist".
    assert "does not exist" in result.output or "Invalid value" in result.output


def test_transport_error_aborts_the_command(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    """A connection failure to hc-ping.com surfaces as TransportError. The clean
    rendering users see is asserted in test_entrypoint.py, which calls `run()`."""
    with respx.mock(base_url=cli_env["HEALTHCHECKS_PING_URL"]) as router:
        router.get("/abc").mock(side_effect=httpx.ConnectError("nope", request=None))
        result = cli_runner.invoke(app, ["ping", "abc"])
    assert result.exit_code != 0
    assert isinstance(result.exception, TransportError)
    assert "network error" in str(result.exception)
