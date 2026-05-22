from __future__ import annotations

import json
from pathlib import Path

import httpx
import respx
from typer.testing import CliRunner

from hc_cli.cli import app

FIXTURES = Path(__file__).parent / "fixtures"


def test_channels_list_table(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = json.loads((FIXTURES / "channels_list.json").read_text())
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/channels/").mock(return_value=httpx.Response(200, json=payload))
        result = cli_runner.invoke(app, ["channels", "list"])
    assert result.exit_code == 0, result.output
    assert "email" in result.output
    assert "slack" in result.output


def test_channels_list_json(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = json.loads((FIXTURES / "channels_list.json").read_text())
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/channels/").mock(return_value=httpx.Response(200, json=payload))
        result = cli_runner.invoke(app, ["--json", "channels", "list"])
    assert result.exit_code == 0, result.output
    parsed = json.loads(result.output)
    assert len(parsed) == 2
