from __future__ import annotations

from typing import TYPE_CHECKING

import typer

from hc_cli.client import HealthchecksClient
from hc_cli.commands import JsonFlag
from hc_cli.output import render_badges, render_json

if TYPE_CHECKING:
    from hc_cli.cli import CliContext


app = typer.Typer(no_args_is_help=True, help="List badge URLs.")


def _ctx(ctx: typer.Context) -> CliContext:
    from hc_cli.cli import CliContext

    obj = ctx.obj
    if not isinstance(obj, CliContext):
        raise typer.Exit(code=2)
    return obj


@app.command("list", help="List badge URLs (one per tag).")
def list_badges(ctx: typer.Context, json_output: JsonFlag = False) -> None:
    cc = _ctx(ctx)
    with HealthchecksClient(cc.settings) as client:
        results = client.list_badges()
    if cc.json_output or json_output:
        render_json({tag: b.raw for tag, b in results.items()})
    else:
        render_badges(results)
