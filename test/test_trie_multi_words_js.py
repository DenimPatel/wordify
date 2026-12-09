"""JS bounded-time/non-recursive searchMultiWords checks (#125).

Mirrors the Python criteria in test/test_trie.py for the JS port:
identical segmentation results (helloworld, uppercase, end-of-word
fallthrough, fresh empty False, invalid-character behaviour),
adversarial a/aa/aaa 'a'*40+'b' under 1s (recursive version took
7195ms at 'a'*30+'b'), depth 'a'*5000 with only 'a' inserted, and a
source check that no recursive call remains. Runs the real trie.js
in Node's vm, following test_trie_js_backtick.py.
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

const probe = `
globalThis.__out = {};
function attempt(fn) {
  try { return 'ok:' + JSON.stringify(fn()); }
  catch (e) { return e.constructor.name + ': ' + e.message; }
}
function mk(words) { const t = new Trie(); words.forEach(w => t.insert(w)); return t; }
const hello = mk(['hello', 'world']);
globalThis.__out.helloworld = attempt(() => hello.searchMultiWords('helloworld'));
globalThis.__out.upper = attempt(() => hello.searchMultiWords('HELLOworld'));
globalThis.__out.trailing = attempt(() => hello.searchMultiWords('helloworldx'));
globalThis.__out.emptyFresh = attempt(() => new Trie().searchMultiWords(''));
const fall = mk(['a', 'abc']);
globalThis.__out.fallthrough = attempt(() => fall.searchMultiWords('abc'));
globalThis.__out.partial = attempt(() => fall.searchMultiWords('ab'));
globalThis.__out.backtick = attempt(() => fall.searchMultiWords('\u0060'));
globalThis.__out.missingFirst = attempt(() => mk(['a']).searchMultiWords('b\u0060'));
const adv = mk(['a', 'aa', 'aaa']);
const start = Date.now();
globalThis.__out.adv = attempt(() => adv.searchMultiWords('a'.repeat(40) + 'b'));
globalThis.__out.advMs = Date.now() - start;
globalThis.__out.depth = attempt(() => mk(['a']).searchMultiWords('a'.repeat(5000)));
`;
vm.runInContext(probe, ctx);

const out = ctx.__out;
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
check('helloworld true', out.helloworld === 'ok:true', out.helloworld);
check('uppercase true', out.upper === 'ok:true', out.upper);
check('trailing char false', out.trailing === 'ok:false', out.trailing);
check('empty fresh false', out.emptyFresh === 'ok:false', out.emptyFresh);
check('end-of-word fallthrough true', out.fallthrough === 'ok:true', out.fallthrough);
check('partial false', out.partial === 'ok:false', out.partial);
check('backtick raises when reached', out.backtick !== 'ok:false' && out.backtick !== 'ok:true', out.backtick);
check('missing child before backtick false', out.missingFirst === 'ok:false', out.missingFirst);
check('adversarial a*40+b false under 1s', out.adv === 'ok:false' && out.advMs < 1000, out.adv + ' in ' + out.advMs + 'ms');
check('depth a*5000 true', out.depth === 'ok:true', out.depth);

if (failures.length) {
  console.error('FAIL\n' + failures.join('\n'));
  process.exit(1);
}
console.log('PASS all JS searchMultiWords scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_js_search_multi_words_bounded_and_nonrecursive(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_js_search_multi_words_source_has_no_recursive_call():
    """The definition is the only searchMultiWords( in trie.js (#125)."""
    source = (ROOT / "assets/js/trie.js").read_text(encoding="utf-8")
    assert source.count("searchMultiWords(") == 1
    assert "this.searchMultiWords" not in source
