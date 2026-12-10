"""``node --check`` syntax gate for the demo JS files (issue #67).

No workflow checked the JS at all (#15 adds pytest only, pages.yml
deploys without a gate), so a syntax error could merge green and ship
a broken demo. ``node --check`` needs no dependencies and no
package.json. Each file is checked with its own invocation:
``node --check a.js b.js`` only checks the first file, so a single
multi-file invocation would silently skip the rest.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

JS_FILES = [
    "assets/js/app.js",
    "assets/js/trie.js",
    "assets/js/wordifier.js",
    "sw.js",
]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
@pytest.mark.parametrize("rel_path", JS_FILES)
def test_js_syntax_check(rel_path):
    target = ROOT / rel_path
    assert target.is_file(), "missing JS file: %s" % rel_path
    result = subprocess.run(
        ["node", "--check", str(target)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, (
        "node --check failed for %s:\n%s%s"
        % (rel_path, result.stdout, result.stderr)
    )
