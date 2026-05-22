from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from hc_cli.errors import ConfigError

DEFAULT_API_URL = "https://healthchecks.io"
DEFAULT_PING_URL = "https://hc-ping.com"

ENV_API_KEY = "HEALTHCHECKS_API_KEY"
ENV_API_URL = "HEALTHCHECKS_API_URL"
ENV_PING_URL = "HEALTHCHECKS_PING_URL"


@dataclass(frozen=True, slots=True)
class Settings:
    api_key: str | None
    api_url: str
    ping_url: str

    def require_api_key(self) -> str:
        if not self.api_key:
            raise ConfigError(
                f"missing API key — set {ENV_API_KEY}, config file, or pass --api-key"
            )
        return self.api_key


def default_config_path(env: dict[str, str] | None = None) -> Path:
    env = env if env is not None else dict(os.environ)
    base = env.get("XDG_CONFIG_HOME")
    if base:
        return Path(base) / "hc-cli" / "config.toml"
    return Path(env.get("HOME", "~")).expanduser() / ".config" / "hc-cli" / "config.toml"


def _load_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise ConfigError(f"failed to read config file {path}: {exc}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid TOML in {path}: {exc}") from exc


def load_settings(
    *,
    api_key: str | None = None,
    api_url: str | None = None,
    ping_url: str | None = None,
    config_path: Path | None = None,
    env: dict[str, str] | None = None,
) -> Settings:
    """Resolve settings using priority: explicit args → env vars → config file → defaults."""
    env = env if env is not None else dict(os.environ)
    path = config_path if config_path is not None else default_config_path(env)
    file_cfg = _load_toml(path) if path.exists() else {}

    resolved_key = api_key or env.get(ENV_API_KEY) or file_cfg.get("api_key")
    resolved_api = api_url or env.get(ENV_API_URL) or file_cfg.get("api_url") or DEFAULT_API_URL
    resolved_ping = (
        ping_url or env.get(ENV_PING_URL) or file_cfg.get("ping_url") or DEFAULT_PING_URL
    )

    return Settings(
        api_key=resolved_key,
        api_url=str(resolved_api).rstrip("/"),
        ping_url=str(resolved_ping).rstrip("/"),
    )


def with_overrides(base: Settings, **overrides: str | None) -> Settings:
    """Return a copy of `base` with any non-None overrides applied."""
    real = {k: v for k, v in overrides.items() if v is not None}
    return replace(base, **real) if real else base
