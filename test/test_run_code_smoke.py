"""Smoke test for run_code.py exact stdout (issue #63).

Runs run_code.py as a subprocess from the repo root (its ``__main__``
guard is therefore exercised; run_code is never imported) and asserts
stdout matches the documented example exactly, including the tokens
'9878724665', '9878SCHOOL', and
['98STRAIN65', '987TRAIN65', '9878SCHOOL'].
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_STDOUT = (
    "\n"
    "Words to number: Query:  9878SCHOOL Response:  9878724665 \n"
    "\n"
    "Number to words: Query:  9878724665 Response:  9878SCHOOL \n"
    "\n"
    "All wodification for Number:  9878724665\n"
    "['98STRAIN65', '987TRAIN65', '9878SCHOOL'] \n"
    "\n"
)


def test_run_code_exact_stdout():
    result = subprocess.run(
        [sys.executable, "run_code.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, f"stderr: {result.stderr!r}"
    assert result.stderr == ""
    assert "9878724665" in result.stdout
    assert "9878SCHOOL" in result.stdout
    assert "['98STRAIN65', '987TRAIN65', '9878SCHOOL']" in result.stdout
    assert result.stdout == EXPECTED_STDOUT
