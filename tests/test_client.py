from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from hc_cli.client import HealthchecksClient
from hc_cli.config import Settings
from hc_cli.errors import ApiError, AuthError, NotFoundError, RateLimitError, TransportError

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def test_list_checks_sends_key_and_parses(settings: Settings) -> None:
    payload = _load("checks_list.json")
    with respx.mock(base_url=settings.api_url) as router:
        route = router.get("/api/v3/checks/").mock(return_value=httpx.Response(200, json=payload))
        with HealthchecksClient(settings) as client:
            results = client.list_checks()
        request = route.calls.last.request
        assert request.headers["X-Api-Key"] == "test-key"
        assert request.headers["User-Agent"].startswith("hc-cli/")
    assert len(results) == 2
    assert results[0].uuid == payload["checks"][0]["uuid"]


def test_list_checks_passes_filters(settings: Settings) -> None:
    payload = {"checks": []}
    with respx.mock(base_url=settings.api_url) as router:
        route = router.get("/api/v3/checks/").mock(return_value=httpx.Response(200, json=payload))
        with HealthchecksClient(settings) as client:
            client.list_checks(tag=["prod", "etl"], slug="nightly-etl")
        params = dict(route.calls.last.request.url.params.multi_items())
        # respx normalizes multi-value to multi-items; just verify presence
        url = str(route.calls.last.request.url)
        assert "tag=prod" in url and "tag=etl" in url
        assert "slug=nightly-etl" in url
        assert params  # not empty


def test_get_check(settings: Settings) -> None:
    payload = _load("check.json")
    with respx.mock(base_url=settings.api_url) as router:
        router.get(f"/api/v3/checks/{payload['uuid']}").mock(
            return_value=httpx.Response(200, json=payload)
        )
        with HealthchecksClient(settings) as client:
            check = client.get_check(payload["uuid"])
    assert check.name == "nightly etl"


def test_create_check_posts_body(settings: Settings) -> None:
    payload = _load("check.json")
    with respx.mock(base_url=settings.api_url) as router:
        route = router.post("/api/v3/checks/").mock(return_value=httpx.Response(201, json=payload))
        with HealthchecksClient(settings) as client:
            client.create_check({"name": "nightly etl", "schedule": "0 2 * * *", "tags": None})
        sent = json.loads(route.calls.last.request.content)
        assert sent == {"name": "nightly etl", "schedule": "0 2 * * *"}


def test_update_check(settings: Settings) -> None:
    payload = _load("check.json")
    with respx.mock(base_url=settings.api_url) as router:
        router.post(f"/api/v3/checks/{payload['uuid']}").mock(
            return_value=httpx.Response(200, json=payload)
        )
        with HealthchecksClient(settings) as client:
            check = client.update_check(payload["uuid"], {"grace": 600})
    assert check.uuid == payload["uuid"]


def test_delete_check(settings: Settings) -> None:
    payload = _load("check.json")
    with respx.mock(base_url=settings.api_url) as router:
        router.delete(f"/api/v3/checks/{payload['uuid']}").mock(
            return_value=httpx.Response(200, json=payload)
        )
        with HealthchecksClient(settings) as client:
            check = client.delete_check(payload["uuid"])
    assert check.uuid == payload["uuid"]


def test_pause_and_resume(settings: Settings) -> None:
    payload = _load("check.json")
    uuid = payload["uuid"]
    with respx.mock(base_url=settings.api_url) as router:
        router.post(f"/api/v3/checks/{uuid}/pause").mock(
            return_value=httpx.Response(200, json={**payload, "status": "paused"})
        )
        router.post(f"/api/v3/checks/{uuid}/resume").mock(
            return_value=httpx.Response(200, json=payload)
        )
        with HealthchecksClient(settings) as client:
            assert client.pause(uuid).status == "paused"
            assert client.resume(uuid).status == "up"


def test_list_pings(settings: Settings) -> None:
    payload = _load("pings_list.json")
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/checks/u/pings/").mock(return_value=httpx.Response(200, json=payload))
        with HealthchecksClient(settings) as client:
            pings = client.list_pings("u")
    assert len(pings) == 2


def test_ping_body_returns_bytes(settings: Settings) -> None:
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/checks/u/pings/3/body").mock(
            return_value=httpx.Response(200, content=b"raw\nbody")
        )
        with HealthchecksClient(settings) as client:
            body = client.ping_body("u", 3)
    assert body == b"raw\nbody"


def test_list_flips(settings: Settings) -> None:
    payload = _load("flips_list.json")
    with respx.mock(base_url=settings.api_url) as router:
        route = router.get("/api/v3/checks/u/flips/").mock(
            return_value=httpx.Response(200, json=payload)
        )
        with HealthchecksClient(settings) as client:
            flips = client.list_flips("u", seconds=3600)
        url = str(route.calls.last.request.url)
        assert "seconds=3600" in url
    assert len(flips) == 2


def test_list_flips_accepts_list_payload(settings: Settings) -> None:
    """API may return a bare list rather than {flips: [...]}."""
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/checks/u/flips/").mock(
            return_value=httpx.Response(200, json=[{"timestamp": "t", "up": 1}])
        )
        with HealthchecksClient(settings) as client:
            flips = client.list_flips("u")
    assert len(flips) == 1


def test_list_channels(settings: Settings) -> None:
    payload = _load("channels_list.json")
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/channels/").mock(return_value=httpx.Response(200, json=payload))
        with HealthchecksClient(settings) as client:
            channels = client.list_channels()
    assert len(channels) == 2


def test_list_badges(settings: Settings) -> None:
    payload = _load("badges_list.json")
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/badges/").mock(return_value=httpx.Response(200, json=payload))
        with HealthchecksClient(settings) as client:
            badges = client.list_badges()
    assert set(badges.keys()) == {"prod", "etl"}


def test_status_handles_empty_body(settings: Settings) -> None:
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/status/").mock(return_value=httpx.Response(200))
        with HealthchecksClient(settings) as client:
            result = client.status()
    assert result == {"status": "ok"}


@pytest.mark.parametrize(
    "status_code, exc_type",
    [
        (401, AuthError),
        (403, AuthError),
        (404, NotFoundError),
        (429, RateLimitError),
        (500, ApiError),
    ],
)
def test_error_mapping(settings: Settings, status_code: int, exc_type: type[ApiError]) -> None:
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/checks/").mock(return_value=httpx.Response(status_code, text="boom"))
        with HealthchecksClient(settings) as client:
            with pytest.raises(exc_type) as exc_info:
                client.list_checks()
    assert exc_info.value.status_code == status_code
    assert exc_info.value.body == "boom"


def test_client_requires_api_key() -> None:
    keyless = Settings(api_key=None, api_url="https://x", ping_url="https://y")
    from hc_cli.errors import ConfigError

    with pytest.raises(ConfigError):
        HealthchecksClient(keyless)


def test_transport_error_wraps_request_error(settings: Settings) -> None:
    """A connection-level failure (e.g. DNS, TLS, timeout) surfaces as TransportError."""
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/checks/").mock(
            side_effect=httpx.ConnectError("Connection refused", request=None)
        )
        with HealthchecksClient(settings) as client:
            with pytest.raises(TransportError) as exc_info:
                client.list_checks()
    assert "network error" in str(exc_info.value)
    assert "ConnectError" in str(exc_info.value)


def test_transport_error_in_ping_body(settings: Settings) -> None:
    with respx.mock(base_url=settings.api_url) as router:
        router.get("/api/v3/checks/u/pings/3/body").mock(
            side_effect=httpx.ReadTimeout("timed out", request=None)
        )
        with HealthchecksClient(settings) as client:
            with pytest.raises(TransportError):
                client.ping_body("u", 3)
