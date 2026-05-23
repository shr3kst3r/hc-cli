from __future__ import annotations

import pytest

from hc_cli.completion import candidates, handle_complete


def test_position_one_returns_top_level_subcommands() -> None:
    names = [v for v, _ in candidates(1, [])]
    assert names == ["status", "ping", "checks", "pings", "flips", "channels", "badges"]


def test_position_two_after_group_returns_subcommands() -> None:
    names = [v for v, _ in candidates(2, ["checks"])]
    assert names == ["list", "get", "create", "update", "delete", "pause", "resume"]


def test_position_two_after_leaf_returns_empty() -> None:
    assert candidates(2, ["status"]) == []
    assert candidates(2, ["ping"]) == []


def test_position_two_after_unknown_group_returns_empty() -> None:
    assert candidates(2, ["mystery"]) == []


def test_beyond_known_depth_returns_empty() -> None:
    assert candidates(3, ["checks", "list"]) == []


def test_handle_complete_emits_value_description_lines(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = handle_complete(["1"])
    assert code == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "status:Get API health status"
    assert any(line.startswith("badges:") for line in lines)


def test_handle_complete_invalid_position_is_noop() -> None:
    assert handle_complete(["not-a-number"]) == 0


def test_handle_complete_empty_argv_is_noop() -> None:
    assert handle_complete([]) == 0
