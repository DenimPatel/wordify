"""Make repo-root imports independent of the pytest invocation cwd.

Pytest normally inserts the repo root into ``sys.path`` for this
package, but that depends on the import mode and working directory.
Inserting it here (derived from this file, never the cwd) keeps
``algorithm``/``utils`` importable from root, ``test/``, ``/tmp``, etc.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
