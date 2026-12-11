"""Central interactive credential handling for HomeOps.

HomeOps obtains a password in exactly one way: a hidden prompt on the
terminal.  Providers never read passwords themselves; they ask this module
and receive a :class:`Secret`.

The rules come from ``ARCHITECTURE.md`` section 5 ("Credentials"),
``SECURITY.md`` ("Interactive credentials") and ``ENGINEERING_PRINCIPLES.md``
sections 5 and 6:

* the password is read with :func:`getpass.getpass`, so the terminal does not
  echo it;
* the password is never accepted from a CLI argument, an environment
  variable, a file or the inventory -- the hidden prompt is the only source;
* nothing is stored: every request prompts again, and there is no
  module-level or class-level cache;
* the value is returned inside a :class:`Secret`, whose ``repr()`` and
  ``str()`` never show it, so an accidental print cannot leak it.

Usage::

    secret = prompt_password("Password for host pve1: ")
    key = secret.reveal()

Failures are reported by raising :class:`CredentialError`.  End of input
(EOF), a terminal that cannot hide the input and an empty password never
produce a password.

Scope
-----

This module only reads a password.  It does not use the value, does not hand
it to SSH or to any other tool, and does not redact secrets in logs; that is
a separate backlog item.  The caller owns the value from the moment
:meth:`Secret.reveal` is called.
"""

from __future__ import annotations

import getpass
import warnings
from collections.abc import Callable

__all__ = [
    "CredentialError",
    "Secret",
    "prompt_password",
]


class CredentialError(RuntimeError):
    """Raised when a password cannot be obtained.

    The error is reported by raising instead of returning a value, so that a
    caller cannot mistake a refused password for an empty one.
    """


class Secret:
    """A string value that does not expose itself when printed.

    The value is only available through :meth:`reveal`.  ``repr()`` and
    ``str()`` return a placeholder, so printing the object, formatting it
    with ``%s`` or embedding it in an f-string cannot leak the value.
    """

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError(f"Secret value must be a string, got {type(value)!r}")
        self._value = value

    def reveal(self) -> str:
        """Return the secret value.

        This is the single explicit way to read the value; everything else
        about the object stays hidden.
        """
        return self._value

    def __repr__(self) -> str:
        return "Secret(<hidden>)"

    def __str__(self) -> str:
        return "Secret(<hidden>)"


def _read_password(prompt: str, reader: Callable[[str], str]) -> str:
    """Read one password with *reader* and return the raw text.

    Raises :class:`CredentialError` when the input ends or when the terminal
    cannot hide the input.
    """
    try:
        with warnings.catch_warnings():
            # getpass falls back to reading the password from the terminal
            # with echo enabled when it cannot control the echo.  That
            # fallback is turned into an error, so a non-interactive run
            # never yields a password.
            warnings.simplefilter("error", getpass.GetPassWarning)
            return reader(prompt)
    except getpass.GetPassWarning as exc:
        raise CredentialError(
            f"cannot read a password for {prompt!r}: "
            "the terminal is not interactive and the input would be echoed"
        ) from exc
    except EOFError as exc:
        raise CredentialError(
            f"cannot read a password for {prompt!r}: "
            "the input ended before a password was entered"
        ) from exc


def prompt_password(
    prompt: str,
    *,
    reader: Callable[[str], str] = getpass.getpass,
) -> Secret:
    """Ask the user for a password on the terminal and return it.

    *prompt* is the text shown to the user.  It must describe what the
    password is for and must never contain a secret itself.  *reader* is the
    function that reads the password; it defaults to :func:`getpass.getpass`,
    which hides the input.  Tests inject their own reader so that no
    terminal is needed.

    Nothing is cached: every call prompts again.

    Raises :class:`CredentialError` when the password cannot be read, namely
    on end of input, on a terminal that cannot hide the input, and on an
    empty password.
    """
    value = _read_password(prompt, reader)
    if not value.strip():
        raise CredentialError(
            f"cannot read a password for {prompt!r}: an empty password was refused"
        )
    return Secret(value)
