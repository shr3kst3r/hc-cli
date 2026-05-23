from __future__ import annotations

from contextlib import AbstractContextManager
from types import TracebackType
from typing import Any

import httpx

from hc_cli import __version__
from hc_cli.config import Settings
from hc_cli.errors import TransportError, from_status
from hc_cli.models import Badge, Channel, Check, Flip, Ping

API_PREFIX = "/api/v3"
USER_AGENT = f"hc-cli/{__version__}"


def _drop_none(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None}


def _transport_msg(method: str, path: str, exc: httpx.RequestError) -> str:
    return f"network error during {method} {path}: {exc.__class__.__name__}: {exc}"


class HealthchecksClient(AbstractContextManager["HealthchecksClient"]):
    """Sync client for the Healthchecks.io v3 management API."""

    def __init__(self, settings: Settings, *, http_client: httpx.Client | None = None) -> None:
        self._settings = settings
        self._owns_client = http_client is None
        api_key = settings.require_api_key()
        self._client = http_client or httpx.Client(
            base_url=settings.api_url,
            headers={
                "X-Api-Key": api_key,
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
            timeout=httpx.Timeout(30.0, connect=10.0),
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

    # --- helpers -----------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        expect_json: bool = True,
    ) -> Any:
        url = f"{API_PREFIX}{path}"
        try:
            response = self._client.request(
                method,
                url,
                params=_drop_none(params or {}) or None,
                json=json_body,
            )
        except httpx.RequestError as exc:
            raise TransportError(_transport_msg(method, url, exc)) from exc
        if response.status_code >= 400:
            raise from_status(response.status_code, response.text)
        if not expect_json or not response.content:
            return None
        return response.json()

    # --- checks ------------------------------------------------------------

    def list_checks(self, *, tag: list[str] | None = None, slug: str | None = None) -> list[Check]:
        params: dict[str, Any] = {}
        if tag:
            params["tag"] = tag
        if slug:
            params["slug"] = slug
        data = self._request("GET", "/checks/", params=params or None)
        return [Check.from_dict(c) for c in data.get("checks", [])]

    def get_check(self, key: str) -> Check:
        data = self._request("GET", f"/checks/{key}")
        return Check.from_dict(data)

    def create_check(self, body: dict[str, Any]) -> Check:
        data = self._request("POST", "/checks/", json_body=_drop_none(body))
        return Check.from_dict(data)

    def update_check(self, uuid: str, body: dict[str, Any]) -> Check:
        data = self._request("POST", f"/checks/{uuid}", json_body=_drop_none(body))
        return Check.from_dict(data)

    def delete_check(self, uuid: str) -> Check:
        data = self._request("DELETE", f"/checks/{uuid}")
        return Check.from_dict(data)

    def pause(self, uuid: str) -> Check:
        data = self._request("POST", f"/checks/{uuid}/pause")
        return Check.from_dict(data)

    def resume(self, uuid: str) -> Check:
        data = self._request("POST", f"/checks/{uuid}/resume")
        return Check.from_dict(data)

    # --- pings / flips -----------------------------------------------------

    def list_pings(self, uuid: str) -> list[Ping]:
        data = self._request("GET", f"/checks/{uuid}/pings/")
        return [Ping.from_dict(p) for p in data.get("pings", [])]

    def ping_body(self, uuid: str, n: int) -> bytes:
        url = f"{API_PREFIX}/checks/{uuid}/pings/{n}/body"
        try:
            response = self._client.get(url)
        except httpx.RequestError as exc:
            raise TransportError(_transport_msg("GET", url, exc)) from exc
        if response.status_code >= 400:
            raise from_status(response.status_code, response.text)
        return response.content

    def list_flips(
        self,
        key: str,
        *,
        seconds: int | None = None,
        start: int | None = None,
        end: int | None = None,
    ) -> list[Flip]:
        params: dict[str, Any] = _drop_none({"seconds": seconds, "start": start, "end": end})
        data = self._request("GET", f"/checks/{key}/flips/", params=params or None)
        if isinstance(data, list):
            return [Flip.from_dict(f) for f in data]
        return [Flip.from_dict(f) for f in data.get("flips", [])]

    # --- channels / badges / status ---------------------------------------

    def list_channels(self) -> list[Channel]:
        data = self._request("GET", "/channels/")
        return [Channel.from_dict(c) for c in data.get("channels", [])]

    def list_badges(self) -> dict[str, Badge]:
        data = self._request("GET", "/badges/")
        return {tag: Badge.from_dict(b) for tag, b in data.get("badges", {}).items()}

    def status(self) -> dict[str, Any]:
        result = self._request("GET", "/status/", expect_json=False)
        return {"status": "ok"} if result is None else result
