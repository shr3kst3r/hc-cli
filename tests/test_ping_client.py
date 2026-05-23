from __future__ import annotations

import httpx
import pytest
import respx

from hc_cli.config import Settings
from hc_cli.errors import RateLimitError, TransportError
from hc_cli.ping_client import PingClient, PingKind, _suffix_for


def test_success_ping_uses_bare_uuid(settings: Settings) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        route = router.get("/abc").mock(return_value=httpx.Response(200, text="OK"))
        with PingClient(settings) as client:
            response = client.ping("abc")
        assert response.status_code == 200
        assert route.calls.last.request.headers["User-Agent"].startswith("hc-cli/")


@pytest.mark.parametrize(
    "kind, suffix",
    [
        ("success", ""),
        ("start", "/start"),
        ("fail", "/fail"),
        ("log", "/log"),
    ],
)
def test_named_ping_suffixes(settings: Settings, kind: PingKind, suffix: str) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        route = router.get(f"/abc{suffix}").mock(return_value=httpx.Response(200))
        with PingClient(settings) as client:
            client.ping("abc", kind=kind)
        assert route.called


def test_exitcode_ping(settings: Settings) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        route = router.get("/abc/7").mock(return_value=httpx.Response(200))
        with PingClient(settings) as client:
            client.ping("abc", kind=7)
        assert route.called


def test_exitcode_validates_range(settings: Settings) -> None:
    with PingClient(settings) as client:
        with pytest.raises(ValueError):
            client.ping("abc", kind=999)


def test_unknown_kind_raises(settings: Settings) -> None:
    """Pass an invalid kind via cast — the runtime guard should still reject it."""
    from typing import cast

    with PingClient(settings) as client:
        with pytest.raises(ValueError):
            client.ping("abc", kind=cast(PingKind, "bogus"))


def test_body_triggers_post(settings: Settings) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        route = router.post("/abc").mock(return_value=httpx.Response(200))
        with PingClient(settings) as client:
            client.ping("abc", body="diagnostic line")
        sent = route.calls.last.request
        assert sent.method == "POST"
        assert sent.content == b"diagnostic line"


def test_body_bytes_passthrough(settings: Settings) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        route = router.post("/abc").mock(return_value=httpx.Response(200))
        with PingClient(settings) as client:
            client.ping("abc", body=b"\x00\x01\x02")
        assert route.calls.last.request.content == b"\x00\x01\x02"


def test_rid_appended_as_query(settings: Settings) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        route = router.get("/abc/start").mock(return_value=httpx.Response(200))
        with PingClient(settings) as client:
            client.ping("abc", kind="start", rid="11111111-1111-1111-1111-111111111111")
        assert "rid=11111111" in str(route.calls.last.request.url)


def test_error_mapping(settings: Settings) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        router.get("/abc").mock(return_value=httpx.Response(429, text="slow down"))
        with PingClient(settings) as client:
            with pytest.raises(RateLimitError):
                client.ping("abc")


def test_ping_client_works_without_api_key() -> None:
    keyless = Settings(api_key=None, api_url="https://x", ping_url="https://ping.example.test")
    with respx.mock(base_url=keyless.ping_url) as router:
        router.get("/abc").mock(return_value=httpx.Response(200))
        with PingClient(keyless) as client:
            response = client.ping("abc")
    assert response.status_code == 200


def test_suffix_for_known_values() -> None:
    assert _suffix_for("success") == ""
    assert _suffix_for("start") == "/start"
    assert _suffix_for(0) == "/0"
    assert _suffix_for(255) == "/255"


def test_transport_error_wraps_request_error(settings: Settings) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        router.get("/abc").mock(side_effect=httpx.ConnectError("nope", request=None))
        with PingClient(settings) as client:
            with pytest.raises(TransportError) as exc_info:
                client.ping("abc")
    assert "network error" in str(exc_info.value)


def test_transport_error_on_post_with_body(settings: Settings) -> None:
    with respx.mock(base_url=settings.ping_url) as router:
        router.post("/abc").mock(side_effect=httpx.ConnectError("nope", request=None))
        with PingClient(settings) as client:
            with pytest.raises(TransportError) as exc_info:
                client.ping("abc", body="hello")
    assert "POST" in str(exc_info.value)
