from __future__ import annotations

import json
from pathlib import Path

import httpx
import respx
from typer.testing import CliRunner

from hc_cli.cli import app

FIXTURES = Path(__file__).parent / "fixtures"


def test_pings_list_table(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = json.loads((FIXTURES / "pings_list.json").read_text())
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/u/pings/").mock(return_value=httpx.Response(200, json=payload))
        result = cli_runner.invoke(app, ["pings", "list", "u"])
    assert result.exit_code == 0, result.output
    assert "success" in result.output
    assert "start" in result.output


def test_pings_body_writes_raw_bytes(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/checks/u/pings/3/body").mock(
            return_value=httpx.Response(200, content=b"raw\nbody")
        )
        result = cli_runner.invoke(app, ["pings", "body", "u", "--n", "3"])
    assert result.exit_code == 0
    assert "raw" in result.output
    assert "body" in result.output


def test_flips_list(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = json.loads((FIXTURES / "flips_list.json").read_text())
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        route = router.get("/api/v3/checks/u/flips/").mock(
            return_value=httpx.Response(200, json=payload)
        )
        result = cli_runner.invoke(app, ["flips", "list", "u", "--seconds", "3600"])
    assert result.exit_code == 0, result.output
    assert "up" in result.output and "down" in result.output
    assert "seconds=3600" in str(route.calls.last.request.url)


def test_flips_list_mutually_exclusive(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    result = cli_runner.invoke(app, ["flips", "list", "u", "--seconds", "60", "--start", "100"])
    assert result.exit_code != 0
    assert "mutually exclusive" in result.output
