from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer

from hc_cli import __version__
from hc_cli.commands import badges, channels, checks, ping, pings, status
from hc_cli.completion import handle_complete
from hc_cli.config import Settings, load_settings


@dataclass(slots=True)
class CliContext:
    settings: Settings
    json_output: bool


app = typer.Typer(
    name="hc",
    help="Command-line client for Healthchecks.io.",
    no_args_is_help=True,
    add_completion=True,
)
app.add_typer(checks.app, name="checks", help="Manage checks.")
app.add_typer(pings.app, name="pings", help="Inspect ping history.")
app.add_typer(pings.flips_app, name="flips", help="Inspect status flips.")
app.add_typer(channels.app, name="channels", help="List notification channels.")
app.add_typer(badges.app, name="badges", help="List badge URLs.")
app.command("status", help="Get API health status.")(status.status_command)
app.command("ping", help="Send a ping to hc-ping.com.")(ping.ping_command)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"hc-cli {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    api_key: Annotated[
        str | None,
        typer.Option(
            "--api-key", envvar="HEALTHCHECKS_API_KEY", help="API key.", show_envvar=False
        ),
    ] = None,
    api_url: Annotated[
        str | None,
        typer.Option(
            "--api-url",
            envvar="HEALTHCHECKS_API_URL",
            help="Management API base URL.",
            show_envvar=False,
        ),
    ] = None,
    ping_url: Annotated[
        str | None,
        typer.Option(
            "--ping-url",
            envvar="HEALTHCHECKS_PING_URL",
            help="Ping endpoint base URL.",
            show_envvar=False,
        ),
    ] = None,
    config: Annotated[
        Path | None,
        typer.Option("--config", help="Path to config TOML.", exists=False, dir_okay=False),
    ] = None,
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Emit machine-readable JSON instead of tables."),
    ] = False,
    show_version: Annotated[
        bool,
        typer.Option(
            "--version", callback=_version_callback, is_eager=True, help="Show version and exit."
        ),
    ] = False,
) -> None:
    """Resolve global config and stash it on the typer context."""
    _ = show_version  # consumed by callback
    settings = load_settings(
        api_key=api_key,
        api_url=api_url,
        ping_url=ping_url,
        config_path=config,
    )
    ctx.obj = CliContext(settings=settings, json_output=json_output)


def run() -> None:
    """Console-script entry point. HcCliError subclasses are click.ClickException, so
    typer prints them as clean error messages and exits with the right code."""
    if len(sys.argv) >= 2 and sys.argv[1] == "__complete":
        raise SystemExit(handle_complete(sys.argv[2:]))
    app()


if __name__ == "__main__":  # pragma: no cover
    run()
