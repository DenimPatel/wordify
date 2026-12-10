"""README quickstart + behaviour matrix (#178): snippet must run."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.MD"


def test_quickstart_and_matrix_present():
    text = README.read_text(encoding="utf-8")
    assert "60-second quickstart" in text
    assert "Input behaviour at a glance" in text
    for needle in ("3–13", "first two digits", "later candidate wins",
                   "generation order", "Unbounded", "first token",
                   "5459 unique words"):
        assert needle in text, needle


def test_readme_usage_snippet_runs():
    text = README.read_text(encoding="utf-8")
    usage = text.split("## Usage", 1)[1]
    blocks = re.findall(r"```python\n(.*?)```", usage, re.S)
    assert blocks, "no python snippet under Usage"
    # Run as `python -c` from the repo root (the documented checkout
    # invocation): a script file in tmp_path would put tmp_path, not
    # the repo, at sys.path[0].
    result = subprocess.run(
        [sys.executable, "-c", blocks[0]],
        capture_output=True, text=True, cwd=ROOT, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "9878SCHOOL" in result.stdout
    assert "9878724665" in result.stdout
