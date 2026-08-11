from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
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


@dataclass(frozen=True, slots=True)
class EntrypointResult:
    exit_code: int
    stdout: str
    stderr: str

    @property
    def output(self) -> str:
        return self.stdout + self.stderr


@pytest.fixture
def run_entrypoint(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Callable[[list[str]], EntrypointResult]:
    """Invoke `hc_cli.cli.run` — the console-script target — in-process.

    `CliRunner.invoke(app, ...)` calls the typer app directly and never reaches
    `run()`, which is the only place `HcCliError` is rendered. Under CliRunner a
    raised `HcCliError` just becomes `result.exception` with an exit code of 1 and
    no message in the output, so exit-code-only assertions there pass even when
    users would be seeing a traceback. Anything asserting on rendered error text
    must use this fixture (or the subprocess tests in test_entrypoint.py) instead.
    """

    def _run(args: list[str]) -> EntrypointResult:
        from hc_cli.cli import run

        monkeypatch.setattr(sys, "argv", ["hc", *args])
        code = 0
        try:
            run()
        except SystemExit as exc:
            if exc.code is None:
                code = 0
            elif isinstance(exc.code, int):
                code = exc.code
            else:
                code = 1
        captured = capsys.readouterr()
        return EntrypointResult(exit_code=code, stdout=captured.out, stderr=captured.err)

    return _run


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
