"""Static-tree shell completion for `hc`.

Invoked as `hc __complete <position> <args...>` by spg's zsh dispatcher.
`position` is 1-indexed against args after `hc` (1 = first word after `hc`).
`args` is the full word list after `hc` as it appears on the command line.
"""

from __future__ import annotations

TOP_LEVEL: tuple[tuple[str, str], ...] = (
    ("status", "Get API health status"),
    ("ping", "Send a ping to hc-ping.com"),
    ("checks", "Manage checks"),
    ("pings", "Inspect ping history"),
    ("flips", "Inspect status flips"),
    ("channels", "List notification channels"),
    ("badges", "List badge URLs"),
)

GROUPS: dict[str, tuple[tuple[str, str], ...]] = {
    "checks": (
        ("list", "List checks"),
        ("get", "Get a single check"),
        ("create", "Create a check"),
        ("update", "Update a check"),
        ("delete", "Delete a check"),
        ("pause", "Pause monitoring"),
        ("resume", "Resume monitoring"),
    ),
    "pings": (
        ("list", "List pings recorded for a check"),
        ("body", "Print a ping's stored body to stdout"),
    ),
    "flips": (("list", "List status flips for a check"),),
    "channels": (("list", "List configured notification channels"),),
    "badges": (("list", "List badge URLs"),),
}


def candidates(position: int, args: list[str]) -> list[tuple[str, str]]:
    if position == 1:
        return list(TOP_LEVEL)
    if position == 2 and args and args[0] in GROUPS:
        return list(GROUPS[args[0]])
    return []


def handle_complete(argv: list[str]) -> int:
    if not argv:
        return 0
    try:
        position = int(argv[0])
    except ValueError:
        return 0
    for value, desc in candidates(position, list(argv[1:])):
        print(f"{value}:{desc}")
    return 0
