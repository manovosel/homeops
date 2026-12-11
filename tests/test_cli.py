"""Tests for the HomeOps command-line entry point.

Standard library only: the suite runs with ``python -m unittest``.
"""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout

from homeops import __version__
from homeops.cli import main


class CliTests(unittest.TestCase):
    """Behaviour of the root command."""

    def test_help_prints_usage_and_exits_zero(self) -> None:
        buffer = io.StringIO()
        with self.assertRaises(SystemExit) as raised:
            with redirect_stdout(buffer):
                main(["--help"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn("usage:", buffer.getvalue())

    def test_version_prints_version_and_exits_zero(self) -> None:
        buffer = io.StringIO()
        with self.assertRaises(SystemExit) as raised:
            with redirect_stdout(buffer):
                main(["--version"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn(__version__, buffer.getvalue())

    def test_no_arguments_prints_help(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            exit_code = main([])
        self.assertEqual(exit_code, 0)
        self.assertIn("usage:", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
