"""Tests for the HomeOps operation risk framework.

Standard library only: the suite runs with ``python -m unittest``.  No real
hosts, no SSH and no network access are involved.
"""

from __future__ import annotations

import unittest
from typing import Any

from homeops.operations import (
    Operation,
    OperationRefused,
    Risk,
    execute,
    operation,
)

MUTATING_RISKS = (Risk.SAFE_WRITE, Risk.DESTRUCTIVE, Risk.HIGH_RISK)


class OperationDeclarationTests(unittest.TestCase):
    """The decorator insists on an explicit, valid risk."""

    def test_missing_risk_is_rejected(self) -> None:
        with self.assertRaises(TypeError):
            operation()
        with self.assertRaises(TypeError):
            operation(risk=None)

    def test_invalid_risk_is_rejected(self) -> None:
        for invalid in ("READ_ONLY", "read_only", "destructive", 1, 0, object()):
            with self.subTest(risk=invalid):
                with self.assertRaises(TypeError):
                    operation(risk=invalid)

    def test_decorator_without_parentheses_is_rejected(self) -> None:
        # Using @operation directly passes the function as the risk argument.
        with self.assertRaises(TypeError):

            @operation  # type: ignore[misc]
            def check_status() -> str:
                return "ok"

    def test_decorator_requires_a_callable(self) -> None:
        with self.assertRaises(TypeError):
            operation(risk=Risk.READ_ONLY)("not a callable")

    def test_decorator_records_name_risk_and_function(self) -> None:
        def check_status() -> str:
            """Docstring of the wrapped function."""
            return "ok"

        decorated = operation(risk=Risk.READ_ONLY)(check_status)

        self.assertIsInstance(decorated, Operation)
        self.assertEqual(decorated.name, "check_status")
        self.assertIs(decorated.risk, Risk.READ_ONLY)
        self.assertIs(decorated.function, check_status)

    def test_operation_is_not_callable(self) -> None:
        decorated = operation(risk=Risk.DESTRUCTIVE)(lambda: "boom")

        with self.assertRaises(TypeError):
            decorated()  # type: ignore[operator]

    def test_operation_rejects_invalid_fields(self) -> None:
        with self.assertRaises(TypeError):
            Operation(name="", risk=Risk.READ_ONLY, function=lambda: None)
        with self.assertRaises(TypeError):
            Operation(name="x", risk="read_only", function=lambda: None)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            Operation(name="x", risk=Risk.READ_ONLY, function="not callable")  # type: ignore[arg-type]


class ExecuteTests(unittest.TestCase):
    """Approval handling of :func:`execute`."""

    def setUp(self) -> None:
        self.calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def _tracked(self, result: Any = "result") -> Operation:
        """Return an operation that records every call it receives."""

        def tracked(*args: Any, **kwargs: Any) -> Any:
            self.calls.append((args, kwargs))
            return result

        tracked.__name__ = "tracked"
        return operation(risk=Risk.SAFE_WRITE)(tracked)

    def test_execute_requires_an_operation(self) -> None:
        with self.assertRaises(TypeError):
            execute(lambda: None)  # type: ignore[arg-type]

    def test_read_only_runs_without_approver(self) -> None:
        @operation(risk=Risk.READ_ONLY)
        def check_status() -> str:
            return "ok"

        self.assertEqual(execute(check_status), "ok")

    def test_read_only_does_not_consult_the_approver(self) -> None:
        seen: list[Any] = []

        def approver(name: str, risk: Risk) -> bool:
            seen.append((name, risk))
            return False

        @operation(risk=Risk.READ_ONLY)
        def check_status() -> str:
            return "ok"

        self.assertEqual(execute(check_status, approver=approver), "ok")
        self.assertEqual(seen, [])

    def test_mutating_risks_do_not_run_without_an_approver(self) -> None:
        for risk in MUTATING_RISKS:
            with self.subTest(risk=risk):

                @operation(risk=risk)
                def mutate() -> str:
                    self.calls.append(((), {}))
                    return "ran"

                with self.assertRaises(OperationRefused):
                    execute(mutate)

                self.assertEqual(self.calls, [])

    def test_non_true_approvals_refuse_the_operation(self) -> None:
        for answer in (False, None, "yes", "True", 1, 0, [], object()):
            with self.subTest(answer=answer):
                calls: list[Any] = []

                @operation(risk=Risk.DESTRUCTIVE)
                def mutate() -> str:
                    calls.append("called")
                    return "ran"

                with self.assertRaises(OperationRefused):
                    execute(mutate, approver=lambda name, risk: answer)

                self.assertEqual(calls, [])

    def test_approver_exception_refuses_the_operation(self) -> None:
        calls: list[Any] = []

        @operation(risk=Risk.HIGH_RISK)
        def mutate() -> str:
            calls.append("called")
            return "ran"

        def approver(name: str, risk: Risk) -> bool:
            raise RuntimeError("boom")

        with self.assertRaises(OperationRefused):
            execute(mutate, approver=approver)

        self.assertEqual(calls, [])

    def test_true_approval_runs_the_operation_and_returns_its_result(self) -> None:
        @operation(risk=Risk.SAFE_WRITE)
        def mutate(value: int, *, suffix: str = "") -> str:
            return f"{value}{suffix}"

        result = execute(mutate, 41, approver=lambda name, risk: True, suffix="!")

        self.assertEqual(result, "41!")

    def test_approver_receives_the_operation_name_and_risk(self) -> None:
        seen: list[tuple[Any, ...]] = []

        def approver(name: str, risk: Risk) -> bool:
            seen.append((name, risk))
            return True

        @operation(risk=Risk.HIGH_RISK)
        def delete_vm() -> None:
            return None

        execute(delete_vm, approver=approver)

        self.assertEqual(seen, [("delete_vm", Risk.HIGH_RISK)])

    def test_execute_forwards_arguments_to_the_operation(self) -> None:
        tracked = self._tracked()

        execute(tracked, 1, 2, approver=lambda name, risk: True, key="value")

        self.assertEqual(self.calls, [((1, 2), {"key": "value"})])

    def test_refusal_reports_the_operation_name_and_risk(self) -> None:
        @operation(risk=Risk.DESTRUCTIVE)
        def prune_snapshots() -> None:
            return None

        with self.assertRaises(OperationRefused) as raised:
            execute(prune_snapshots)

        refusal = raised.exception
        self.assertEqual(refusal.operation_name, "prune_snapshots")
        self.assertIs(refusal.risk, Risk.DESTRUCTIVE)
        self.assertIn("prune_snapshots", str(refusal))

    def test_documented_limitation_direct_call_bypasses_the_framework(self) -> None:
        # The wrapped function stays reachable, so a provider that calls it
        # directly bypasses this framework. Hardening against that deliberate
        # bypass is out of scope, but the behaviour is documented and tested.
        calls: list[Any] = []

        @operation(risk=Risk.DESTRUCTIVE)
        def mutate() -> str:
            calls.append("called")
            return "ran"

        self.assertEqual(mutate.function(), "ran")
        self.assertEqual(calls, ["called"])


if __name__ == "__main__":
    unittest.main()
