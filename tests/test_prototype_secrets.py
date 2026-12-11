"""Tests for the prototype secret check (pytest; standard library otherwise).

No SSH, no network: the script is executed locally against repository fixtures and
against a synthetic sample written into pytest's temporary directory.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CHECK_SECRETS = REPO_ROOT / "prototypes" / "check-secrets.sh"
FIXTURE_DIR = REPO_ROOT / "tests" / "fixtures" / "prototype"


def run_check(*paths: Path) -> subprocess.CompletedProcess[str]:
    """Run check-secrets.sh over the given files."""
    return subprocess.run(
        [str(CHECK_SECRETS), *(str(path) for path in paths)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_fixtures_exist() -> None:
    fixtures = sorted(FIXTURE_DIR.glob("*.txt"))
    assert fixtures, f"no fixtures found in {FIXTURE_DIR}"


def test_fixtures_contain_no_secrets() -> None:
    fixtures = sorted(FIXTURE_DIR.glob("*.txt"))
    result = run_check(*fixtures)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout == ""


def test_synthetic_secret_is_reported_without_the_secret(tmp_path: Path) -> None:
    fake_key = "A" * 43 + "="
    sample = tmp_path / "sample.txt"
    sample.write_text(f"peer {fake_key}\npassword: hunter2\n", encoding="utf-8")

    result = run_check(sample)

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        f"{sample}:1: wireguard-key",
        f"{sample}:2: secret-key-value",
    ]
    assert fake_key not in result.stdout
    assert "hunter2" not in result.stdout
