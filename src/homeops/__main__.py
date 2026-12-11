"""Allow ``python -m homeops`` to run the HomeOps command line."""

from __future__ import annotations

import sys

from homeops.cli import main

if __name__ == "__main__":
    sys.exit(main())
