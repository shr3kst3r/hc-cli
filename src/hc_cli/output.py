from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from typing import Any

from rich.console import Console
from rich.table import Table

from hc_cli.models import Badge, Channel, Check, Flip, Ping


def console() -> Console:
    """Return a fresh Console so COLUMNS/env changes (notably in tests) are honored."""
    return Console()


def err_console() -> Console:
    return Console(stderr=True)


def _to_jsonable(value: Any) -> Any:
    if hasattr(value, "raw") and isinstance(getattr(value, "raw", None), dict):
        return value.raw
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    if isinstance(value, list):
        return [_to_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: _to_jsonable(v) for k, v in value.items()}
    return value


def render_json(value: Any) -> None:
    console().print_json(json.dumps(_to_jsonable(value), default=str))


def render_checks(checks: list[Check]) -> None:
    table = Table(title=f"Checks ({len(checks)})")
    table.add_column("uuid", style="cyan", no_wrap=True)
    table.add_column("name")
    table.add_column("status")
    table.add_column("tags")
    table.add_column("last ping")
    table.add_column("n")
    for c in checks:
        table.add_row(
            c.id,
            c.name,
            _status_text(c.status),
            c.tags,
            c.last_ping or "-",
            str(c.n_pings),
        )
    console().print(table)


def render_check_detail(check: Check) -> None:
    fields = [
        ("uuid", check.id),
        ("name", check.name),
        ("slug", check.slug),
        ("status", _status_text(check.status)),
        ("tags", check.tags),
        ("desc", check.desc),
        ("timeout", check.timeout),
        ("schedule", check.schedule),
        ("tz", check.tz),
        ("grace", check.grace),
        ("manual_resume", check.manual_resume),
        ("methods", check.methods or "(any)"),
        ("n_pings", check.n_pings),
        ("last_ping", check.last_ping or "-"),
        ("next_ping", check.next_ping or "-"),
        ("last_duration", check.last_duration),
        ("ping_url", check.ping_url),
        ("update_url", check.update_url),
        ("pause_url", check.pause_url),
        ("resume_url", check.resume_url),
        ("badge_url", check.badge_url),
        ("channels", check.channels),
    ]
    table = Table(show_header=False, title=f"Check: {check.name}")
    table.add_column("field", style="bold")
    table.add_column("value")
    for k, v in fields:
        table.add_row(k, "" if v is None else str(v))
    console().print(table)


def render_pings(pings: list[Ping]) -> None:
    table = Table(title=f"Pings ({len(pings)})")
    table.add_column("n", justify="right")
    table.add_column("type")
    table.add_column("date")
    table.add_column("method")
    table.add_column("remote")
    table.add_column("duration")
    table.add_column("exit")
    for p in pings:
        table.add_row(
            "" if p.n is None else str(p.n),
            p.type,
            p.date,
            p.method or "-",
            p.remote_addr or "-",
            "-" if p.duration is None else f"{p.duration:.3f}s",
            "-" if p.exitstatus is None else str(p.exitstatus),
        )
    console().print(table)


def render_flips(flips: list[Flip]) -> None:
    table = Table(title=f"Flips ({len(flips)})")
    table.add_column("timestamp")
    table.add_column("state")
    for f in flips:
        table.add_row(f.timestamp, "up" if f.up == 1 else "down")
    console().print(table)


def render_channels(channels: list[Channel]) -> None:
    table = Table(title=f"Channels ({len(channels)})")
    table.add_column("id", style="cyan")
    table.add_column("kind")
    table.add_column("name")
    for c in channels:
        table.add_row(c.id, c.kind, c.name)
    console().print(table)


def render_badges(badges: dict[str, Badge]) -> None:
    table = Table(title=f"Badges ({len(badges)})")
    table.add_column("tag", style="cyan")
    table.add_column("svg3")
    table.add_column("json3")
    for tag, badge in sorted(badges.items()):
        table.add_row(tag, badge.svg3, badge.json3_url)
    console().print(table)


def render_kv(title: str, items: list[tuple[str, Any]]) -> None:
    table = Table(show_header=False, title=title)
    table.add_column("field", style="bold")
    table.add_column("value")
    for k, v in items:
        table.add_row(k, "" if v is None else str(v))
    console().print(table)


def _status_text(status: str) -> str:
    color = {
        "up": "green",
        "down": "red",
        "grace": "yellow",
        "paused": "blue",
        "new": "white",
        "started": "cyan",
    }.get(status, "white")
    return f"[{color}]{status}[/{color}]"
