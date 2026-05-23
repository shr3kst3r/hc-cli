from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Annotated

import typer

from hc_cli.client import HealthchecksClient
from hc_cli.commands import JsonFlag
from hc_cli.output import render_flips, render_json, render_pings

if TYPE_CHECKING:
    from hc_cli.cli import CliContext


app = typer.Typer(no_args_is_help=True, help="Inspect ping history.")
flips_app = typer.Typer(no_args_is_help=True, help="Inspect status flips.")


def _ctx(ctx: typer.Context) -> CliContext:
    from hc_cli.cli import CliContext

    obj = ctx.obj
    if not isinstance(obj, CliContext):
        raise typer.Exit(code=2)
    return obj


@app.command("list", help="List pings recorded for a check.")
def list_pings(
    ctx: typer.Context,
    uuid: Annotated[str, typer.Argument(help="Check UUID.")],
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    with HealthchecksClient(cc.settings) as client:
        results = client.list_pings(uuid)
    if cc.json_output or json_output:
        render_json([p.raw for p in results])
    else:
        render_pings(results)


@app.command("body", help="Print a ping's stored body to stdout.")
def ping_body(
    ctx: typer.Context,
    uuid: Annotated[str, typer.Argument(help="Check UUID.")],
    n: Annotated[int, typer.Option("--n", help="Ping number (1 = first ping ever).")],
) -> None:
    cc = _ctx(ctx)
    with HealthchecksClient(cc.settings) as client:
        body = client.ping_body(uuid, n)
    sys.stdout.buffer.write(body)


@flips_app.command("list", help="List status changes (flips) for a check.")
def list_flips(
    ctx: typer.Context,
    key: Annotated[str, typer.Argument(help="Check UUID or unique_key.")],
    seconds: Annotated[
        int | None,
        typer.Option(
            "--seconds", help="Look back this many seconds (mutually exclusive with --start/--end)."
        ),
    ] = None,
    start: Annotated[
        int | None,
        typer.Option("--start", help="Unix timestamp lower bound."),
    ] = None,
    end: Annotated[
        int | None,
        typer.Option("--end", help="Unix timestamp upper bound."),
    ] = None,
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    if seconds is not None and (start is not None or end is not None):
        raise typer.BadParameter("--seconds is mutually exclusive with --start/--end.")
    with HealthchecksClient(cc.settings) as client:
        results = client.list_flips(key, seconds=seconds, start=start, end=end)
    if cc.json_output or json_output:
        render_json([f.raw for f in results])
    else:
        render_flips(results)
