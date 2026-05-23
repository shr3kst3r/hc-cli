from __future__ import annotations

from typing import Annotated

import typer

JsonFlag = Annotated[
    bool,
    typer.Option("--json", help="Emit machine-readable JSON instead of tables."),
]
"""Reusable per-subcommand `--json` option. OR-ed with the root `--json` flag."""
