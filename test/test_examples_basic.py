"""examples/basic.py mirrors run_code.py stdout exactly (#36)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run(script):
    return subprocess.run(
        [sys.executable, script],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )


def test_basic_example_matches_run_code_stdout():
    basic = _run("examples/basic.py")
    shim = _run("run_code.py")
    assert basic.returncode == 0, basic.stderr
    assert shim.returncode == 0, shim.stderr
    assert basic.stdout == shim.stdout
    assert "9878SCHOOL" in basic.stdout
