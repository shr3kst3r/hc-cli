from __future__ import annotations

import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import respx
from typer.testing import CliRunner

# Keep rich tables wide enough to render content without truncation in CI/test runs.
os.environ.setdefault("COLUMNS", "200")

from hc_cli.config import Settings

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        api_key="test-key",
        api_url="https://hc.example.test",
        ping_url="https://ping.example.test",
    )


@pytest.fixture
def keyless_settings() -> Settings:
    return Settings(
        api_key=None,
        api_url="https://hc.example.test",
        ping_url="https://ping.example.test",
    )


@pytest.fixture
def cli_runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def fixture_loader() -> Any:
    def _load(name: str) -> Any:
        return json.loads((FIXTURES / name).read_text())

    return _load


@pytest.fixture
def cli_env(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Set env vars so `hc` commands use the test settings automatically."""
    env = {
        "HEALTHCHECKS_API_KEY": "test-key",
        "HEALTHCHECKS_API_URL": "https://hc.example.test",
        "HEALTHCHECKS_PING_URL": "https://ping.example.test",
    }
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    # Point XDG away from any real config to keep load_settings hermetic.
    monkeypatch.setenv("XDG_CONFIG_HOME", "/nonexistent-xdg")
    return env


@pytest.fixture
def respx_mock() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=False) as mock:
        yield mock
