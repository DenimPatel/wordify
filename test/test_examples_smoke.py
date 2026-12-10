"""Cookbook examples run end-to-end from the repo root (#186)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run(script):
    result = subprocess.run(
        [sys.executable, script],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, (script, result.stderr)
    return result.stdout


def test_custom_dictionary_example():
    out = _run("examples/custom_dictionary.py")
    assert "9878724665 -> 9878SCHOOL" in out
    assert "5574992 -> 55PIZZA" in out


def test_batch_csv_example():
    out = _run("examples/batch_csv.py")
    assert "9878724665 -> 9878SCHOOL" in out
    assert "5574992 -> 55PIZZA" in out
    assert "2222222 -> (no match)" in out


def test_error_handling_example():
    out = _run("examples/error_handling.py")
    assert "cannot contain 0 or 1" in out
    assert "at most 13" in out
    assert "FileNotFoundError" in out
    assert "no match 2222222 -> ''" in out
    assert "unloaded -> ''" in out


def test_readme_links_examples():
    readme = (ROOT / "README.MD").read_text(encoding="utf-8")
    for script in ("examples/basic.py", "examples/custom_dictionary.py",
                   "examples/batch_csv.py", "examples/error_handling.py"):
        assert script in readme, script
