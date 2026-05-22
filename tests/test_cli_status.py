from __future__ import annotations

import httpx
import respx
from typer.testing import CliRunner

from hc_cli.cli import app


def test_status_empty_body(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/status/").mock(return_value=httpx.Response(200))
        result = cli_runner.invoke(app, ["status"])
    assert result.exit_code == 0, result.output
    assert "ok" in result.output


def test_status_json(cli_runner: CliRunner, cli_env: dict[str, str]) -> None:
    with respx.mock(base_url=cli_env["HEALTHCHECKS_API_URL"]) as router:
        router.get("/api/v3/status/").mock(return_value=httpx.Response(200))
        result = cli_runner.invoke(app, ["--json", "status"])
    assert result.exit_code == 0, result.output
    import json as _json

    parsed = _json.loads(result.output)
    assert parsed == {"status": "ok"}
