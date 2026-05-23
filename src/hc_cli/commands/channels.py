from __future__ import annotations

from typing import TYPE_CHECKING

import typer

from hc_cli.client import HealthchecksClient
from hc_cli.commands import JsonFlag
from hc_cli.output import render_channels, render_json

if TYPE_CHECKING:
    from hc_cli.cli import CliContext


app = typer.Typer(no_args_is_help=True, help="List notification channels.")


def _ctx(ctx: typer.Context) -> CliContext:
    from hc_cli.cli import CliContext

    obj = ctx.obj
    if not isinstance(obj, CliContext):
        raise typer.Exit(code=2)
    return obj


@app.command("list", help="List configured notification channels.")
def list_channels(ctx: typer.Context, json_output: JsonFlag = False) -> None:
    cc = _ctx(ctx)
    with HealthchecksClient(cc.settings) as client:
        results = client.list_channels()
    if cc.json_output or json_output:
        render_json([c.raw for c in results])
    else:
        render_channels(results)
