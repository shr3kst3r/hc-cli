from __future__ import annotations

from contextlib import AbstractContextManager
from types import TracebackType
from typing import Literal

import httpx

from hc_cli import __version__
from hc_cli.config import Settings
from hc_cli.errors import TransportError, from_status

PingKind = Literal["success", "start", "fail", "log"]
USER_AGENT = f"hc-cli/{__version__}"


class PingClient(AbstractContextManager["PingClient"]):
    """Client for sending pings to hc-ping.com."""

    def __init__(self, settings: Settings, *, http_client: httpx.Client | None = None) -> None:
        self._settings = settings
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(
            base_url=settings.ping_url,
            headers={"User-Agent": USER_AGENT},
            timeout=httpx.Timeout(10.0, connect=5.0),
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def ping(
        self,
        uuid: str,
        *,
        kind: PingKind | int = "success",
        rid: str | None = None,
        body: bytes | str | None = None,
    ) -> httpx.Response:
        suffix = _suffix_for(kind)
        path = f"/{uuid}{suffix}"
        params = {"rid": rid} if rid else None

        try:
            if body is None:
                response = self._client.get(path, params=params)
            else:
                data = body.encode("utf-8") if isinstance(body, str) else body
                response = self._client.post(path, params=params, content=data)
        except httpx.RequestError as exc:
            method = "GET" if body is None else "POST"
            raise TransportError(
                f"network error during {method} {path}: {exc.__class__.__name__}: {exc}"
            ) from exc

        if response.status_code >= 400:
            raise from_status(response.status_code, response.text)
        return response


def _suffix_for(kind: PingKind | int) -> str:
    if isinstance(kind, int):
        if not 0 <= kind <= 255:
            raise ValueError(f"exit code must be 0-255, got {kind}")
        return f"/{kind}"
    if kind == "success":
        return ""
    if kind in ("start", "fail", "log"):
        return f"/{kind}"
    raise ValueError(f"unknown ping kind: {kind!r}")
