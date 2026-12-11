"""Operation risk classification and enforcement for HomeOps.

Every HomeOps operation carries an explicit risk classification, and the core
runs operations through :func:`execute`.  Providers declare the risk of the
operations they expose; the core decides whether approval is required and
refuses to run an operation that was not approved.  This is the enforcement
point described in ``ARCHITECTURE.md`` section 6 ("Operation Safety Model").

The risk levels are the ones defined by the architecture document::

    READ_ONLY
    SAFE_WRITE
    DESTRUCTIVE
    HIGH_RISK

Usage::

    @operation(risk=Risk.DESTRUCTIVE)
    def prune_snapshots(repository: str) -> int:
        ...

    execute(prune_snapshots, "backup", approver=confirm)

Scope
-----

This module only decides *whether* an operation may run.  Approval prompts,
typed confirmation phrases and non-interactive handling belong to the separate
"Confirmation framework" backlog item and are deliberately not implemented
here.  The approver is a plain callable that receives the operation name and
its risk, and it must return exactly ``True`` to allow the operation to run.

Documented limitation
---------------------

The wrapped function stays reachable as :attr:`Operation.function`, so a
provider that calls it directly bypasses this framework entirely.  Hardening
against that deliberate bypass is explicitly out of scope; the core must
therefore always go through :func:`execute`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import Any

__all__ = [
    "Operation",
    "OperationRefused",
    "Risk",
    "execute",
    "operation",
]


class Risk(Enum):
    """Risk classification of a HomeOps operation.

    The members mirror the classification list in ``ARCHITECTURE.md`` section
    6.  ``READ_ONLY`` operations only inspect state and never need approval;
    every other level requires an explicit approval before it may run.
    """

    READ_ONLY = "read_only"
    SAFE_WRITE = "safe_write"
    DESTRUCTIVE = "destructive"
    HIGH_RISK = "high_risk"


@dataclass(frozen=True, slots=True)
class Operation:
    """A callable operation with an explicit risk classification.

    An ``Operation`` is a description, not a callable: it deliberately does
    not implement ``__call__`` so that operations cannot be run by accident.
    Use :func:`execute` to run one.
    """

    name: str
    risk: Risk
    function: Callable[..., Any]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise TypeError("Operation.name must be a non-empty string")
        if not isinstance(self.risk, Risk):
            raise TypeError(
                f"Operation.risk must be a Risk value, got {self.risk!r}"
            )
        if not callable(self.function):
            raise TypeError(
                f"Operation.function must be callable, got {self.function!r}"
            )


class OperationRefused(RuntimeError):
    """Raised when an operation is not allowed to run.

    The refusal is reported by raising instead of returning a value, so that
    a caller cannot mistake a refused operation for a successful one.
    """

    def __init__(self, name: str, risk: Risk, reason: str) -> None:
        super().__init__(f"operation {name!r} ({risk.name}) refused: {reason}")
        self.operation_name = name
        self.risk = risk
        self.reason = reason


def operation(risk: Risk) -> Callable[[Callable[..., Any]], Operation]:
    """Declare an operation and its risk classification.

    The risk is mandatory: calling the decorator without an explicit
    :class:`Risk` value raises :class:`TypeError` at definition time.  The
    decorator returns an :class:`Operation`, which is not callable itself.

    >>> @operation(risk=Risk.READ_ONLY)
    ... def check_status() -> str:
    ...     return "ok"
    >>> check_status.name, check_status.risk
    ('check_status', <Risk.READ_ONLY: 'read_only'>)
    """
    if not isinstance(risk, Risk):
        raise TypeError(
            "operation() requires an explicit Risk value for 'risk', "
            f"got {risk!r}"
        )

    def decorator(func: Callable[..., Any]) -> Operation:
        if not callable(func):
            raise TypeError(
                f"operation() can only decorate callables, got {func!r}"
            )
        name = getattr(func, "__name__", None) or type(func).__name__
        return Operation(name=name, risk=risk, function=func)

    return decorator


def execute(
    operation: Operation,
    *args: Any,
    approver: Callable[[str, Risk], Any] | None = None,
    **kwargs: Any,
) -> Any:
    """Run an operation, enforcing the approval rules of its risk level.

    ``READ_ONLY`` operations run without approval.  Every other risk level
    requires an ``approver``: a plain callable that receives the operation
    name and its risk and must return exactly ``True``.  A missing approver,
    any other return value and any exception raised by the approver refuse
    the operation, which is then reported by raising :class:`OperationRefused`
    without the wrapped function ever being called.
    """
    if not isinstance(operation, Operation):
        raise TypeError(
            f"execute() requires an Operation, got {operation!r}"
        )

    if operation.risk is Risk.READ_ONLY:
        return operation.function(*args, **kwargs)

    if approver is None:
        raise OperationRefused(
            operation.name,
            operation.risk,
            f"no approver was provided for a {operation.risk.name} operation",
        )

    try:
        approved = approver(operation.name, operation.risk)
    except Exception as exc:  # noqa: BLE001 - any approver failure refuses.
        raise OperationRefused(
            operation.name,
            operation.risk,
            f"the approver raised {exc!r}",
        ) from exc

    if approved is not True:
        raise OperationRefused(
            operation.name,
            operation.risk,
            f"the approver did not return True (returned {approved!r})",
        )

    return operation.function(*args, **kwargs)
