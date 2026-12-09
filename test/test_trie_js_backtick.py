"""JS Trie backtick regression checks (assets/js/trie.js), issue #68.

No JS test runner exists, so this runs the real trie.js + wordifier.js
in Node's vm (following test_app_empty_submit.py) and probes '`':
insert must throw without creating a '-1' expando child (charCode
'a' - 1), search('z') must stay False, and 'az`' leaves the Trie
unchanged. Normal a-z is unchanged; empty/non-string inserts throw
(#120 intentional change from #68-era insert('') marking the root).
"""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const repo = process.argv[2];
const ctx = { console };
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(repo, 'assets/js/trie.js'), 'utf8'), ctx);
vm.runInContext(fs.readFileSync(path.join(repo, 'assets/js/wordifier.js'), 'utf8'), ctx);

const probe = `
globalThis.__out = {};
function attempt(fn) {
  try { fn(); return 'no-error'; }
  catch (e) { return e.constructor.name + ': ' + e.message; }
}
const t = new Trie();
globalThis.__out.insertBacktick = attempt(() => t.insert('\u0060'));
globalThis.__out.hasMinusOne = Object.keys(t.root.children).includes('-1');
globalThis.__out.searchZ = t.search('z');
globalThis.__out.searchBacktick = attempt(() => t.search('\u0060'));
const t2 = new Trie();
globalThis.__out.insertAzBacktick = attempt(() => t2.insert('az\u0060'));
globalThis.__out.azNoPartialChild = t2.root.children[0] === null && t2.root.children[25] === null;
globalThis.__out.searchAz = t2.search('az');
const t3 = new Trie();
t3.insert('school');
globalThis.__out.normalSearch = t3.search('school') && t3.search('z') === false;
const t4 = new Trie();
globalThis.__out.emptyInsert = attempt(() => t4.insert(''));
globalThis.__out.emptySearchAfter = t4.search('');
globalThis.__out.nonStringInserts = [null, 123, ['a']].map(bad => attempt(() => t4.insert(bad)));
globalThis.__out.emptyNoMutation = t4.root.children.every(c => c === null) && t4.isEndOfWord !== true && t4.root.isEndOfWord === false;
`;
vm.runInContext(probe, ctx);

const out = ctx.__out;
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
check('insert backtick throws', out.insertBacktick !== 'no-error', out.insertBacktick);
check('no -1 expando', out.hasMinusOne === false, JSON.stringify(out));
check('search z false', out.searchZ === false, String(out.searchZ));
check('search backtick throws', out.searchBacktick !== 'no-error', out.searchBacktick);
check('insert az-backtick throws', out.insertAzBacktick !== 'no-error', out.insertAzBacktick);
check('az-backtick no partial children', out.azNoPartialChild === true, JSON.stringify(out));
check('search az false', out.searchAz === false, String(out.searchAz));
check('normal a-z unchanged', out.normalSearch === true, JSON.stringify(out));
check('empty insert throws (#120)', out.emptyInsert !== 'no-error', out.emptyInsert);
check('search empty false after rejected insert (#120)', out.emptySearchAfter === false, JSON.stringify(out));
check('non-string inserts throw naming string (#120)', Array.isArray(out.nonStringInserts) && out.nonStringInserts.every(m => m !== 'no-error' && /string/.test(m)), JSON.stringify(out.nonStringInserts));
check('empty/non-string inserts leave Trie unchanged (#120)', out.emptyNoMutation === true, JSON.stringify(out));

if (failures.length) {
  console.error('FAIL\n' + failures.join('\n'));
  process.exit(1);
}
console.log('PASS all JS trie backtick scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_js_trie_backtick_rejected(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
