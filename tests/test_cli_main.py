from __future__ import annotations

import ast
import importlib.metadata
import re
from pathlib import Path

from typer.testing import CliRunner

import hc_cli
from hc_cli import __version__
from hc_cli.cli import app
from hc_cli.errors import HcCliError


def test_version_flag(cli_runner: CliRunner) -> None:
    result = cli_runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_help_lists_all_commands(cli_runner: CliRunner) -> None:
    result = cli_runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for cmd in ("checks", "pings", "flips", "channels", "badges", "status", "ping"):
        assert cmd in result.output


def test_run_entrypoint_exists() -> None:
    """Sanity check: the console-script target is importable and callable."""
    from hc_cli.cli import run

    assert callable(run)


def _imports_click(tree: ast.Module) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(
            a.name.split(".")[0] == "click" for a in node.names
        ):
            return True
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "click":
            return True
    return False


def test_hc_cli_error_is_not_a_click_exception() -> None:
    """Error rendering must not ride on a click/typer base class.

    HcCliError used to subclass click.ClickException. typer >=0.26 vendors its own
    click (typer._click) and only catches *its* ClickException, so real-click
    exceptions escaped the runner and users got a traceback — which is why typer was
    pinned <0.26. The pin is gone; this keeps the coupling from creeping back.
    """
    bases = [f"{b.__module__}.{b.__qualname__}" for b in HcCliError.__mro__]
    assert not [b for b in bases if "click" in b], bases
    assert issubclass(HcCliError, Exception)


def test_no_module_imports_click_directly() -> None:
    """click is deliberately undeclared in pyproject.toml, so nothing may import it.

    typer >=0.26 dropped click as a dependency, so a direct import would only work by
    accident of resolution — exactly the failure that broke `uv tool install .` before.
    """
    package_root = Path(hc_cli.__file__).parent
    offenders = [
        str(path.relative_to(package_root))
        for path in package_root.rglob("*.py")
        if _imports_click(ast.parse(path.read_text()))
    ]
    assert not offenders, offenders


def test_typer_is_uncapped() -> None:
    """The <0.26 cap was a stopgap for the ClickException coupling; it must stay gone."""
    requires = importlib.metadata.requires("hc-cli") or []
    typer_req = next((r for r in requires if re.match(r"typer\b", r)), None)
    assert typer_req is not None, requires
    assert "<" not in typer_req, typer_req
