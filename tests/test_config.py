from __future__ import annotations

from pathlib import Path

import pytest

from hc_cli.config import (
    DEFAULT_API_URL,
    DEFAULT_PING_URL,
    Settings,
    default_config_path,
    load_settings,
    with_overrides,
)
from hc_cli.errors import ConfigError


def test_defaults_when_nothing_set(tmp_path: Path) -> None:
    s = load_settings(env={}, config_path=tmp_path / "missing.toml")
    assert s.api_key is None
    assert s.api_url == DEFAULT_API_URL
    assert s.ping_url == DEFAULT_PING_URL


def test_env_overrides_defaults(tmp_path: Path) -> None:
    env = {
        "HEALTHCHECKS_API_KEY": "ENV_KEY",
        "HEALTHCHECKS_API_URL": "https://env.api/",
        "HEALTHCHECKS_PING_URL": "https://env.ping/",
    }
    s = load_settings(env=env, config_path=tmp_path / "missing.toml")
    assert s.api_key == "ENV_KEY"
    assert s.api_url == "https://env.api"  # trailing slash stripped
    assert s.ping_url == "https://env.ping"


def test_config_file_used_when_env_missing(tmp_path: Path) -> None:
    cfg = tmp_path / "config.toml"
    cfg.write_text(
        'api_key  = "FILE_KEY"\napi_url  = "https://file.api"\nping_url = "https://file.ping"\n'
    )
    s = load_settings(env={}, config_path=cfg)
    assert s.api_key == "FILE_KEY"
    assert s.api_url == "https://file.api"
    assert s.ping_url == "https://file.ping"


def test_flag_beats_env_beats_file(tmp_path: Path) -> None:
    cfg = tmp_path / "config.toml"
    cfg.write_text('api_key = "FILE"\napi_url = "https://file.api"\n')
    env = {"HEALTHCHECKS_API_KEY": "ENV", "HEALTHCHECKS_API_URL": "https://env.api"}
    s = load_settings(api_key="FLAG", env=env, config_path=cfg)
    assert s.api_key == "FLAG"
    assert s.api_url == "https://env.api"  # no flag for api_url here


def test_invalid_toml_raises(tmp_path: Path) -> None:
    cfg = tmp_path / "config.toml"
    cfg.write_text("not = valid = toml")
    with pytest.raises(ConfigError):
        load_settings(env={}, config_path=cfg)


def test_default_config_path_uses_xdg() -> None:
    p = default_config_path(env={"XDG_CONFIG_HOME": "/tmp/cfg", "HOME": "/home/me"})
    assert p == Path("/tmp/cfg/hc-cli/config.toml")


def test_default_config_path_falls_back_to_home() -> None:
    p = default_config_path(env={"HOME": "/home/me"})
    assert p == Path("/home/me/.config/hc-cli/config.toml")


def test_require_api_key_raises_when_missing() -> None:
    s = Settings(api_key=None, api_url="x", ping_url="y")
    with pytest.raises(ConfigError):
        s.require_api_key()


def test_require_api_key_returns_when_set() -> None:
    s = Settings(api_key="k", api_url="x", ping_url="y")
    assert s.require_api_key() == "k"


def test_with_overrides_is_partial() -> None:
    s = Settings(api_key="a", api_url="b", ping_url="c")
    assert with_overrides(s, api_key="z") == Settings(api_key="z", api_url="b", ping_url="c")
    assert with_overrides(s) == s
