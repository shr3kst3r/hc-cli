from __future__ import annotations

import json
from pathlib import Path

import httpx
import respx
from typer.testing import CliRunner

from hc_cli.cli import app

FIXTURES = Path(__file__).parent / "fixtures"


def test_badges_list(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = json.loads((FIXTURES / "badges_list.json").read_text())
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/badges/").mock(return_value=httpx.Response(200, json=payload))
        result = cli_runner.invoke(app, ["badges", "list"])
    assert result.exit_code == 0, result.output
    assert "prod" in result.output
    assert "etl" in result.output


def test_badges_list_json(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    payload = json.loads((FIXTURES / "badges_list.json").read_text())
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/badges/").mock(return_value=httpx.Response(200, json=payload))
        result = cli_runner.invoke(app, ["--json", "badges", "list"])
    assert result.exit_code == 0, result.output
    parsed = json.loads(result.output)
    assert set(parsed.keys()) == {"prod", "etl"}
