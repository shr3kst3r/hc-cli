from __future__ import annotations

import json
from pathlib import Path

from hc_cli.models import Badge, Channel, Check, Flip, Ping

FIXTURES = Path(__file__).parent / "fixtures"


def test_check_from_dict_roundtrip() -> None:
    data = json.loads((FIXTURES / "check.json").read_text())
    c = Check.from_dict(data)
    assert c.uuid == data["uuid"]
    assert c.name == "nightly etl"
    assert c.status == "up"
    assert c.tags == "prod etl"
    assert c.schedule == "0 2 * * *"
    assert c.grace == 900
    assert c.n_pings == 42
    assert c.raw == data
    assert c.id == data["uuid"]


def test_check_id_falls_back_to_unique_key() -> None:
    c = Check.from_dict({"name": "n", "slug": "n", "status": "up", "unique_key": "u"})
    assert c.uuid is None
    assert c.id == "u"


def test_ping_from_dict_roundtrip() -> None:
    pings_payload = json.loads((FIXTURES / "pings_list.json").read_text())
    pings = [Ping.from_dict(p) for p in pings_payload["pings"]]
    assert len(pings) == 2
    assert pings[0].type == "success"
    assert pings[0].duration == 172.341
    assert pings[1].duration is None


def test_flip_from_dict() -> None:
    data = json.loads((FIXTURES / "flips_list.json").read_text())
    flips = [Flip.from_dict(f) for f in data["flips"]]
    assert flips[0].up == 1
    assert flips[1].up == 0


def test_channel_from_dict() -> None:
    data = json.loads((FIXTURES / "channels_list.json").read_text())
    channels = [Channel.from_dict(c) for c in data["channels"]]
    assert channels[0].kind == "email"
    assert channels[1].kind == "slack"


def test_badge_from_dict() -> None:
    data = json.loads((FIXTURES / "badges_list.json").read_text())
    badges = {tag: Badge.from_dict(b) for tag, b in data["badges"].items()}
    assert "prod" in badges
    assert badges["prod"].svg3.endswith("prod.svg")
    assert badges["prod"].json3_url.endswith("prod.json")
