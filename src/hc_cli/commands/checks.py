from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Any

import typer

from hc_cli.client import HealthchecksClient
from hc_cli.commands import JsonFlag
from hc_cli.models import Check
from hc_cli.output import render_check_detail, render_checks, render_json

if TYPE_CHECKING:
    from hc_cli.cli import CliContext


app = typer.Typer(no_args_is_help=True, help="Manage checks.")


def _ctx(ctx: typer.Context) -> CliContext:
    from hc_cli.cli import CliContext  # late import to avoid cycle

    obj = ctx.obj
    if not isinstance(obj, CliContext):
        raise typer.Exit(code=2)
    return obj


def _emit_check(check: Check, *, as_json: bool) -> None:
    if as_json:
        render_json(check.raw)
    else:
        render_check_detail(check)


@app.command("list", help="List checks. Filter by --tag (repeatable) and/or --slug.")
def list_checks(
    ctx: typer.Context,
    tag: Annotated[
        list[str] | None,
        typer.Option("--tag", help="Filter by tag (repeatable; AND logic)."),
    ] = None,
    slug: Annotated[str | None, typer.Option("--slug", help="Filter by exact slug.")] = None,
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    as_json = cc.json_output or json_output
    with HealthchecksClient(cc.settings) as client:
        results = client.list_checks(tag=tag, slug=slug)
    if as_json:
        render_json([c.raw for c in results])
    else:
        render_checks(results)


@app.command("get", help="Get a single check by UUID or unique_key.")
def get_check(
    ctx: typer.Context,
    key: Annotated[str, typer.Argument(help="Check UUID or unique_key.")],
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    with HealthchecksClient(cc.settings) as client:
        check = client.get_check(key)
    _emit_check(check, as_json=cc.json_output or json_output)


def _build_create_body(
    *,
    name: str | None,
    slug: str | None,
    tags: str | None,
    desc: str | None,
    timeout: int | None,
    schedule: str | None,
    tz: str | None,
    grace: int | None,
    channels: str | None,
    unique: list[str] | None,
    manual_resume: bool | None,
    methods: str | None,
    start_kw: str | None,
    success_kw: str | None,
    failure_kw: str | None,
    filter_subject: bool | None,
    filter_body: bool | None,
) -> dict[str, Any]:
    if timeout is not None and schedule is not None:
        raise typer.BadParameter("--timeout and --schedule are mutually exclusive.")
    body: dict[str, Any] = {
        "name": name,
        "slug": slug,
        "tags": tags,
        "desc": desc,
        "timeout": timeout,
        "schedule": schedule,
        "tz": tz,
        "grace": grace,
        "channels": channels,
        "manual_resume": manual_resume,
        "methods": methods,
        "start_kw": start_kw,
        "success_kw": success_kw,
        "failure_kw": failure_kw,
        "filter_subject": filter_subject,
        "filter_body": filter_body,
    }
    if unique:
        body["unique"] = unique
    return body


@app.command("create", help="Create a check.")
def create_check(
    ctx: typer.Context,
    name: Annotated[str, typer.Option("--name", help="Display name.")],
    slug: Annotated[str | None, typer.Option("--slug")] = None,
    tags: Annotated[str | None, typer.Option("--tags", help="Space-separated tags.")] = None,
    desc: Annotated[str | None, typer.Option("--desc", help="Description.")] = None,
    timeout: Annotated[int | None, typer.Option("--timeout", help="Period in seconds.")] = None,
    schedule: Annotated[str | None, typer.Option("--schedule", help="Cron expression.")] = None,
    tz: Annotated[str | None, typer.Option("--tz", help="Timezone for the schedule.")] = None,
    grace: Annotated[int | None, typer.Option("--grace", help="Grace time in seconds.")] = None,
    channels: Annotated[
        str | None,
        typer.Option("--channels", help="'*' for all, '' for none, or CSV of channel IDs."),
    ] = None,
    unique: Annotated[
        list[str] | None,
        typer.Option("--unique", help="Field(s) to use for uniqueness check (repeatable)."),
    ] = None,
    manual_resume: Annotated[
        bool | None,
        typer.Option(
            "--manual-resume/--no-manual-resume", help="Require manual resume from paused."
        ),
    ] = None,
    methods: Annotated[
        str | None,
        typer.Option("--methods", help="Set to 'POST' to require POST pings."),
    ] = None,
    start_kw: Annotated[str | None, typer.Option("--start-kw")] = None,
    success_kw: Annotated[str | None, typer.Option("--success-kw")] = None,
    failure_kw: Annotated[str | None, typer.Option("--failure-kw")] = None,
    filter_subject: Annotated[
        bool | None,
        typer.Option("--filter-subject/--no-filter-subject"),
    ] = None,
    filter_body: Annotated[
        bool | None,
        typer.Option("--filter-body/--no-filter-body"),
    ] = None,
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    body = _build_create_body(
        name=name,
        slug=slug,
        tags=tags,
        desc=desc,
        timeout=timeout,
        schedule=schedule,
        tz=tz,
        grace=grace,
        channels=channels,
        unique=unique,
        manual_resume=manual_resume,
        methods=methods,
        start_kw=start_kw,
        success_kw=success_kw,
        failure_kw=failure_kw,
        filter_subject=filter_subject,
        filter_body=filter_body,
    )
    with HealthchecksClient(cc.settings) as client:
        check = client.create_check(body)
    _emit_check(check, as_json=cc.json_output or json_output)


@app.command("update", help="Update a check.")
def update_check(
    ctx: typer.Context,
    uuid: Annotated[str, typer.Argument(help="Check UUID.")],
    name: Annotated[str | None, typer.Option("--name")] = None,
    slug: Annotated[str | None, typer.Option("--slug")] = None,
    tags: Annotated[str | None, typer.Option("--tags")] = None,
    desc: Annotated[str | None, typer.Option("--desc")] = None,
    timeout: Annotated[int | None, typer.Option("--timeout")] = None,
    schedule: Annotated[str | None, typer.Option("--schedule")] = None,
    tz: Annotated[str | None, typer.Option("--tz")] = None,
    grace: Annotated[int | None, typer.Option("--grace")] = None,
    channels: Annotated[str | None, typer.Option("--channels")] = None,
    manual_resume: Annotated[
        bool | None,
        typer.Option("--manual-resume/--no-manual-resume"),
    ] = None,
    methods: Annotated[str | None, typer.Option("--methods")] = None,
    start_kw: Annotated[str | None, typer.Option("--start-kw")] = None,
    success_kw: Annotated[str | None, typer.Option("--success-kw")] = None,
    failure_kw: Annotated[str | None, typer.Option("--failure-kw")] = None,
    filter_subject: Annotated[
        bool | None,
        typer.Option("--filter-subject/--no-filter-subject"),
    ] = None,
    filter_body: Annotated[
        bool | None,
        typer.Option("--filter-body/--no-filter-body"),
    ] = None,
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    body = _build_create_body(
        name=name,
        slug=slug,
        tags=tags,
        desc=desc,
        timeout=timeout,
        schedule=schedule,
        tz=tz,
        grace=grace,
        channels=channels,
        unique=None,
        manual_resume=manual_resume,
        methods=methods,
        start_kw=start_kw,
        success_kw=success_kw,
        failure_kw=failure_kw,
        filter_subject=filter_subject,
        filter_body=filter_body,
    )
    with HealthchecksClient(cc.settings) as client:
        check = client.update_check(uuid, body)
    _emit_check(check, as_json=cc.json_output or json_output)


@app.command("delete", help="Delete a check.")
def delete_check(
    ctx: typer.Context,
    uuid: Annotated[str, typer.Argument(help="Check UUID.")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation.")] = False,
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    if not yes and not typer.confirm(f"Delete check {uuid}?", default=False):
        raise typer.Abort()
    with HealthchecksClient(cc.settings) as client:
        check = client.delete_check(uuid)
    _emit_check(check, as_json=cc.json_output or json_output)


@app.command("pause", help="Pause monitoring for a check.")
def pause_check(
    ctx: typer.Context,
    uuid: Annotated[str, typer.Argument(help="Check UUID.")],
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    with HealthchecksClient(cc.settings) as client:
        check = client.pause(uuid)
    _emit_check(check, as_json=cc.json_output or json_output)


@app.command("resume", help="Resume monitoring for a paused check.")
def resume_check(
    ctx: typer.Context,
    uuid: Annotated[str, typer.Argument(help="Check UUID.")],
    json_output: JsonFlag = False,
) -> None:
    cc = _ctx(ctx)
    with HealthchecksClient(cc.settings) as client:
        check = client.resume(uuid)
    _emit_check(check, as_json=cc.json_output or json_output)
