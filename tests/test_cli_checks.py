from __future__ import annotations

import json
from pathlib import Path

import httpx
import respx
from typer.testing import CliRunner

from hc_cli.cli import app
from hc_cli.errors import AuthError, TransportError

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def test_list_table_output(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = _load("checks_list.json")
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(return_value=httpx.Response(200, json=payload))
        result = cli_runner.invoke(app, ["checks", "list"])
    assert result.exit_code == 0, result.output
    assert "nightly etl" in result.output
    assert "queue worker" in result.output


def test_list_json_output(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = _load("checks_list.json")
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(return_value=httpx.Response(200, json=payload))
        result = cli_runner.invoke(app, ["--json", "checks", "list"])
    assert result.exit_code == 0, result.output
    parsed = json.loads(result.output)
    assert isinstance(parsed, list)
    assert parsed[0]["name"] == "nightly etl"


def test_get_check(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = _load("check.json")
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get(f"/api/v3/checks/{payload['uuid']}").mock(
            return_value=httpx.Response(200, json=payload)
        )
        result = cli_runner.invoke(app, ["checks", "get", payload["uuid"]])
    assert result.exit_code == 0, result.output
    assert "nightly etl" in result.output
    assert payload["uuid"] in result.output


def test_create_check_posts_body(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = _load("check.json")
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        route = router.post("/api/v3/checks/").mock(return_value=httpx.Response(201, json=payload))
        result = cli_runner.invoke(
            app,
            ["checks", "create", "--name", "nightly etl", "--schedule", "0 2 * * *", "--tz", "UTC"],
        )
    assert result.exit_code == 0, result.output
    sent = json.loads(route.calls.last.request.content)
    assert sent == {"name": "nightly etl", "schedule": "0 2 * * *", "tz": "UTC"}


def test_create_rejects_timeout_and_schedule(
    cli_runner: CliRunner, cli_env: dict[str, str]
) -> None:
    result = cli_runner.invoke(
        app,
        ["checks", "create", "--name", "x", "--timeout", "60", "--schedule", "0 * * * *"],
    )
    assert result.exit_code != 0
    assert "mutually exclusive" in result.output


def test_pause_and_resume(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = _load("check.json")
    uuid = payload["uuid"]
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.post(f"/api/v3/checks/{uuid}/pause").mock(
            return_value=httpx.Response(200, json={**payload, "status": "paused"})
        )
        router.post(f"/api/v3/checks/{uuid}/resume").mock(
            return_value=httpx.Response(200, json=payload)
        )
        paused = cli_runner.invoke(app, ["checks", "pause", uuid])
        resumed = cli_runner.invoke(app, ["checks", "resume", uuid])
    assert paused.exit_code == 0, paused.output
    assert "paused" in paused.output
    assert resumed.exit_code == 0, resumed.output
    assert "up" in resumed.output


def test_delete_requires_confirmation(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = _load("check.json")
    uuid = payload["uuid"]
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        route = router.delete(f"/api/v3/checks/{uuid}").mock(
            return_value=httpx.Response(200, json=payload)
        )
        # decline confirmation
        declined = cli_runner.invoke(app, ["checks", "delete", uuid], input="n\n")
        assert declined.exit_code != 0
        assert not route.called

        # accept via --yes
        accepted = cli_runner.invoke(app, ["checks", "delete", uuid, "--yes"])
    assert accepted.exit_code == 0, accepted.output
    assert route.called


def test_update_check(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = _load("check.json")
    uuid = payload["uuid"]
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        route = router.post(f"/api/v3/checks/{uuid}").mock(
            return_value=httpx.Response(200, json=payload)
        )
        result = cli_runner.invoke(app, ["checks", "update", uuid, "--grace", "600"])
    assert result.exit_code == 0, result.output
    sent = json.loads(route.calls.last.request.content)
    assert sent == {"grace": 600}


def test_auth_error_aborts_the_command(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    """CliRunner bypasses `run()`, so it sees the raw exception, not the rendered text.

    What the user actually sees for this case is asserted in test_entrypoint.py.
    """
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(return_value=httpx.Response(401, text="nope"))
        result = cli_runner.invoke(app, ["checks", "list"])
    assert result.exit_code != 0
    assert isinstance(result.exception, AuthError)
    assert "401" in str(result.exception)


def test_json_flag_after_subcommand(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    """`hc checks list --json` (flag after the subcommand) should emit JSON."""
    payload = _load("checks_list.json")
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(return_value=httpx.Response(200, json=payload))
        result = cli_runner.invoke(app, ["checks", "list", "--json"])
    assert result.exit_code == 0, result.output
    parsed = json.loads(result.output)
    assert isinstance(parsed, list)
    assert parsed[0]["name"] == "nightly etl"


def test_transport_error_aborts_the_command(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    """A connection failure surfaces as TransportError; rendering is asserted in
    test_entrypoint.py, which goes through the real entry point."""
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/").mock(
            side_effect=httpx.ConnectError("connection refused", request=None)
        )
        result = cli_runner.invoke(app, ["checks", "list"])
    assert result.exit_code != 0
    assert isinstance(result.exception, TransportError)
    assert "network error" in str(result.exception)
