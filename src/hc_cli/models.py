from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _opt_str(v: Any) -> str | None:
    return None if v is None else str(v)


@dataclass(slots=True)
class Check:
    name: str
    slug: str
    status: str
    uuid: str | None = None
    unique_key: str | None = None
    tags: str = ""
    desc: str = ""
    grace: int | None = None
    n_pings: int = 0
    last_ping: str | None = None
    next_ping: str | None = None
    last_duration: int | None = None
    manual_resume: bool = False
    methods: str = ""
    start_kw: str = ""
    success_kw: str = ""
    failure_kw: str = ""
    filter_subject: bool = False
    filter_body: bool = False
    timeout: int | None = None
    schedule: str | None = None
    tz: str | None = None
    badge_url: str | None = None
    ping_url: str | None = None
    update_url: str | None = None
    pause_url: str | None = None
    resume_url: str | None = None
    channels: str = ""
    started: bool = False
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Check:
        return cls(
            name=data.get("name", ""),
            slug=data.get("slug", ""),
            status=data.get("status", ""),
            uuid=data.get("uuid"),
            unique_key=data.get("unique_key"),
            tags=data.get("tags", ""),
            desc=data.get("desc", ""),
            grace=data.get("grace"),
            n_pings=data.get("n_pings", 0) or 0,
            last_ping=_opt_str(data.get("last_ping")),
            next_ping=_opt_str(data.get("next_ping")),
            last_duration=data.get("last_duration"),
            manual_resume=bool(data.get("manual_resume", False)),
            methods=data.get("methods", "") or "",
            start_kw=data.get("start_kw", "") or "",
            success_kw=data.get("success_kw", "") or "",
            failure_kw=data.get("failure_kw", "") or "",
            filter_subject=bool(data.get("filter_subject", False)),
            filter_body=bool(data.get("filter_body", False)),
            timeout=data.get("timeout"),
            schedule=data.get("schedule"),
            tz=data.get("tz"),
            badge_url=data.get("badge_url"),
            ping_url=data.get("ping_url"),
            update_url=data.get("update_url"),
            pause_url=data.get("pause_url"),
            resume_url=data.get("resume_url"),
            channels=data.get("channels", "") or "",
            started=bool(data.get("started", False)),
            raw=data,
        )

    @property
    def id(self) -> str:
        return self.uuid or self.unique_key or ""


@dataclass(slots=True)
class Ping:
    type: str
    date: str
    n: int | None = None
    scheme: str | None = None
    remote_addr: str | None = None
    method: str | None = None
    ua: str | None = None
    duration: float | None = None
    body_url: str | None = None
    exitstatus: int | None = None
    rid: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Ping:
        return cls(
            type=data.get("type", ""),
            date=data.get("date", ""),
            n=data.get("n"),
            scheme=data.get("scheme"),
            remote_addr=data.get("remote_addr"),
            method=data.get("method"),
            ua=data.get("ua"),
            duration=data.get("duration"),
            body_url=data.get("body_url"),
            exitstatus=data.get("exitstatus"),
            rid=data.get("rid"),
            raw=data,
        )


@dataclass(slots=True)
class Flip:
    timestamp: str
    up: int
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Flip:
        return cls(
            timestamp=data.get("timestamp", ""),
            up=int(data.get("up", 0)),
            raw=data,
        )


@dataclass(slots=True)
class Channel:
    id: str
    name: str
    kind: str
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Channel:
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            kind=data.get("kind", ""),
            raw=data,
        )


@dataclass(slots=True)
class Badge:
    svg: str
    svg3: str
    json_url: str
    json3_url: str
    shields: str
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Badge:
        return cls(
            svg=data.get("svg", ""),
            svg3=data.get("svg3", ""),
            json_url=data.get("json", ""),
            json3_url=data.get("json3", ""),
            shields=data.get("shields", ""),
            raw=data,
        )
