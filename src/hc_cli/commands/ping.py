from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer

from hc_cli.commands import JsonFlag
from hc_cli.output import console
from hc_cli.ping_client import PingClient, PingKind

if TYPE_CHECKING:
    from hc_cli.cli import CliContext


def _ctx(ctx: typer.Context) -> CliContext:
    from hc_cli.cli import CliContext

    obj = ctx.obj
    if not isinstance(obj, CliContext):
        raise typer.Exit(code=2)
    return obj


def ping_command(
    ctx: typer.Context,
    uuid: Annotated[str, typer.Argument(help="Check UUID.")],
    start: Annotated[
        bool, typer.Option("--start", help="Mark job start (enables duration tracking).")
    ] = False,
    fail: Annotated[bool, typer.Option("--fail", help="Mark job failure.")] = False,
    log: Annotated[
        bool, typer.Option("--log", help="Send a log line without changing status.")
    ] = False,
    exitcode: Annotated[
        int | None,
        typer.Option(
            "--exitcode", min=0, max=255, help="Exit status (0 = success, anything else = failure)."
        ),
    ] = None,
    rid: Annotated[
        str | None,
        typer.Option("--rid", help="Client-chosen run id (UUID) to pair start/end."),
    ] = None,
    body: Annotated[
        str | None,
        typer.Option(
            "--body", help="Send a request body (use --body-file for binary or large input)."
        ),
    ] = None,
    body_file: Annotated[
        Path | None,
        typer.Option(
            "--body-file",
            help="Read request body from a file.",
            exists=True,
            dir_okay=False,
            readable=True,
            resolve_path=True,
        ),
    ] = None,
    json_output: JsonFlag = False,
) -> None:
    """Send a ping to hc-ping.com. Default is a success ping."""
    cc = _ctx(ctx)
    chosen = [name for name, v in (("--start", start), ("--fail", fail), ("--log", log)) if v]
    if exitcode is not None:
        chosen.append("--exitcode")
    if len(chosen) > 1:
        raise typer.BadParameter(f"choose at most one of: {', '.join(chosen)}")
    if body is not None and body_file is not None:
        raise typer.BadParameter("--body and --body-file are mutually exclusive.")

    kind: PingKind | int
    if exitcode is not None:
        kind = exitcode
    elif start:
        kind = "start"
    elif fail:
        kind = "fail"
    elif log:
        kind = "log"
    else:
        kind = "success"

    payload: bytes | str | None
    if body_file is not None:
        payload = body_file.read_bytes()
    else:
        payload = body

    with PingClient(cc.settings) as client:
        response = client.ping(uuid, kind=kind, rid=rid, body=payload)

    if cc.json_output or json_output:
        from hc_cli.output import render_json

        render_json(
            {
                "status_code": response.status_code,
                "body_limit": response.headers.get("Ping-Body-Limit"),
                "text": response.text,
            }
        )
    else:
        console().print(f"[green]ok[/green] {response.status_code} — {response.text or 'no body'}")
