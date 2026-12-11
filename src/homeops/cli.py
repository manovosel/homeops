"""Command-line interface for HomeOps.

Only the root command exists at this stage. Subcommands (``list``, ``check``,
``backup``, ``restore-check``, ``report``) are introduced by later backlog
items, as described in ``docs/architecture/ARCHITECTURE.md``.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from homeops import __version__

PROG = "homeops"

DESCRIPTION = (
    "Safe, extensible command-line tool for checking, backing up, and "
    "maintaining self-hosted infrastructure."
)

EPILOG = "Read-only inspection is the only functionality implemented so far."


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the HomeOps command line."""
    parser = argparse.ArgumentParser(
        prog=PROG,
        description=DESCRIPTION,
        epilog=EPILOG,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{PROG} {__version__}",
        help="show the HomeOps version and exit",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the HomeOps command line.

    Returns the process exit code. ``argparse`` handles ``--help`` and
    ``--version`` itself and exits with status 0.
    """
    parser = build_parser()
    parser.parse_args(argv)
    # No subcommands exist yet, so the root command only describes itself.
    parser.print_help()
    return 0
