"""HomeOps: safe, extensible inspection tooling for self-hosted infrastructure.

The package intentionally keeps its initial surface small. The command-line
interface lives in :mod:`homeops.cli`; providers, inventory handling and the
result model are added by later backlog items.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
