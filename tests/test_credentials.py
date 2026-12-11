"""Tests for the central interactive credential handling.

Standard library only: the suite runs with ``python -m unittest``.  No real
terminal, no SSH and no network access are involved.
"""

from __future__ import annotations

import argparse
import getpass
import inspect
import io
import sys
import unittest
import warnings
from contextlib import redirect_stderr
from typing import Any

from homeops.cli import build_parser
from homeops.credentials import CredentialError, Secret, prompt_password

PASSWORD_WORDS = ("password", "passwd", "secret", "token", "credential")


def _parser_actions(parser: argparse.ArgumentParser) -> list[argparse.Action]:
    """Return every action of *parser*, including nested subparsers.

    argparse has no public accessor for its action list, so the private
    ``_actions`` attribute is used here.
    """
    actions: list[argparse.Action] = []
    for action in parser._actions:
        actions.append(action)
        choices = getattr(action, "choices", None)
        if isinstance(choices, dict):
            for subparser in choices.values():
                actions.extend(_parser_actions(subparser))
    return actions


class SecretTests(unittest.TestCase):
    """The wrapper hides the value it carries."""

    def test_value_is_revealed_only_explicitly(self) -> None:
        secret = Secret("hunter2")

        self.assertEqual(secret.reveal(), "hunter2")

    def test_repr_and_str_do_not_contain_the_value(self) -> None:
        secret = Secret("hunter2")

        self.assertNotIn("hunter2", repr(secret))
        self.assertNotIn("hunter2", str(secret))

    def test_string_formatting_does_not_contain_the_value(self) -> None:
        secret = Secret("hunter2")

        for rendered in (
            f"{secret}",
            f"{secret!s}",
            f"{secret!r}",
            "%s" % secret,
            "%r" % secret,
            "{}".format(secret),
        ):
            with self.subTest(rendered=rendered):
                self.assertNotIn("hunter2", rendered)

    def test_secret_requires_a_string_value(self) -> None:
        with self.assertRaises(TypeError):
            Secret(b"hunter2")  # type: ignore[arg-type]


class PromptPasswordTests(unittest.TestCase):
    """The prompt reads a password and returns it inside a ``Secret``."""

    def test_password_is_returned_inside_a_secret(self) -> None:
        def reader(prompt: str) -> str:
            return "hunter2"

        secret = prompt_password("Password: ", reader=reader)

        self.assertIsInstance(secret, Secret)
        self.assertEqual(secret.reveal(), "hunter2")

    def test_prompt_text_comes_from_the_caller(self) -> None:
        seen: list[str] = []

        def reader(prompt: str) -> str:
            seen.append(prompt)
            return "hunter2"

        prompt_password("Password for host pve1: ", reader=reader)

        self.assertEqual(seen, ["Password for host pve1: "])

    def test_eof_raises(self) -> None:
        def reader(prompt: str) -> str:
            raise EOFError

        with self.assertRaises(CredentialError):
            prompt_password("Password: ", reader=reader)

    def test_empty_input_raises(self) -> None:
        def reader(prompt: str) -> str:
            return ""

        with self.assertRaises(CredentialError):
            prompt_password("Password: ", reader=reader)

    def test_non_interactive_terminal_raises(self) -> None:
        # getpass warns and falls back to echoing the input when it cannot
        # control the terminal; the warning must not be ignored.
        def reader(prompt: str) -> str:
            warnings.warn(
                "Can not control echo on the terminal.",
                getpass.GetPassWarning,
            )
            return "hunter2"

        with self.assertRaises(CredentialError):
            prompt_password("Password: ", reader=reader)

    def test_no_value_is_kept_between_two_calls(self) -> None:
        calls: list[str] = []

        def reader(prompt: str) -> str:
            calls.append(prompt)
            return f"secret-{len(calls)}"

        first = prompt_password("First: ", reader=reader)
        second = prompt_password("Second: ", reader=reader)

        # Every request prompts again, and no earlier value is reused.
        self.assertEqual(calls, ["First: ", "Second: "])
        self.assertIsNot(first, second)
        self.assertEqual(first.reveal(), "secret-1")
        self.assertEqual(second.reveal(), "secret-2")

        module = sys.modules["homeops.credentials"]
        for container in (vars(module), vars(Secret)):
            for value in container.values():
                if isinstance(value, str):
                    with self.subTest(value=value):
                        self.assertNotIn("secret-1", value)

    def test_default_reader_is_getpass_getpass(self) -> None:
        default = inspect.signature(prompt_password).parameters["reader"].default

        self.assertIs(default, getpass.getpass)


class CliPasswordOptionTests(unittest.TestCase):
    """The command line never accepts a password."""

    def test_parser_has_no_option_that_accepts_a_password(self) -> None:
        parser = build_parser()

        for action in _parser_actions(parser):
            names = [option.lower() for option in action.option_strings]
            names.append((action.dest or "").lower())
            for name in names:
                for word in PASSWORD_WORDS:
                    with self.subTest(option=name, word=word):
                        self.assertNotIn(word, name)

        help_text = parser.format_help().lower()
        for word in PASSWORD_WORDS:
            with self.subTest(help_text=help_text):
                self.assertNotIn(word, help_text)

    def test_parser_rejects_a_password_option(self) -> None:
        parser = build_parser()

        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                parser.parse_args(["--password", "hunter2"])

        self.assertNotEqual(raised.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
