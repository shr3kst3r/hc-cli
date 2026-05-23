from __future__ import annotations

from typing import TYPE_CHECKING

import typer

from hc_cli.client import HealthchecksClient
from hc_cli.commands import JsonFlag
from hc_cli.output import render_json, render_kv

if TYPE_CHECKING:
    from hc_cli.cli import CliContext


def _ctx(ctx: typer.Context) -> CliContext:
    from hc_cli.cli import CliContext

    obj = ctx.obj
    if not isinstance(obj, CliContext):
        raise typer.Exit(code=2)
    return obj


def status_command(ctx: typer.Context, json_output: JsonFlag = False) -> None:
    """Check the API's basic health (verifies API key and connectivity)."""
    cc = _ctx(ctx)
    with HealthchecksClient(cc.settings) as client:
        result = client.status()
    if cc.json_output or json_output:
        render_json(result)
    else:
        render_kv("API status", list(result.items()))
