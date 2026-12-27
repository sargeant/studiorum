"""scripts/pip-audit.sh reads its ignore file and fails on overdue reviews."""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "pip-audit.sh"


def _run(tmp_path: Path, ignores: str) -> subprocess.CompletedProcess[str]:
    """The script with a ``uv`` that prints its arguments and finds nothing."""
    uv = tmp_path / "uv"
    uv.write_text('#!/bin/sh\necho "uv $*"\n')
    uv.chmod(0o755)
    ignore_file = tmp_path / "ignore.txt"
    ignore_file.write_text(ignores)
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "PIP_AUDIT_IGNORE_FILE": str(ignore_file),
    }
    return subprocess.run(
        ["bash", str(SCRIPT), "--desc=off"], env=env, capture_output=True, text=True
    )


def test_ignores_are_passed_until_their_review_date(tmp_path: Path) -> None:
    result = _run(tmp_path, "# note\n\nCVE-1  2999-01-01  Not used here")

    assert result.returncode == 0
    assert "--ignore-vuln CVE-1 --desc=off" in result.stdout


def test_an_empty_ignore_file_is_fine(tmp_path: Path) -> None:
    result = _run(tmp_path, "# nothing ignored\n")

    assert result.returncode == 0
    assert "--ignore-vuln" not in result.stdout


def test_an_overdue_review_fails(tmp_path: Path) -> None:
    result = _run(tmp_path, "CVE-1  2020-01-01  Not used here\n")

    assert result.returncode == 1
    assert "CVE-1 was due for review on 2020-01-01: Not used here" in result.stdout


@pytest.mark.parametrize("line", ["CVE-1", "CVE-1  2999-01-01", "CVE-1  soon  Later"])
def test_an_ignore_needs_a_date_and_a_reason(tmp_path: Path, line: str) -> None:
    result = _run(tmp_path, line + "\n")

    assert result.returncode == 1
    assert "needs a review date" in result.stdout
