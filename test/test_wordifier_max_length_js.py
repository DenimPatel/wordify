"""JS max-length guard for the wordifier port (assets/js/wordifier.js), #73.

Mirrors the Python MAX_NUMBER_LENGTH policy: cleaned number input
over the limit raises WordifierError (stating the limit) for
numberToWords/allWordifications, coherent with the <3-char guard
from #70; at-limit input still returns a result (possibly '').
Runs the real trie.js + wordifier.js in Node's vm (as in
test_wordifier_short_inputs_js.py).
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
  try { return 'ok:' + JSON.stringify(fn()); }
  catch (e) { return e.constructor.name + ': ' + e.message; }
}
const t = new Trie();
['school', 'train', 'strain', 'pizza'].forEach(w => t.insert(w));
const w = new Wordifier(t);
globalThis.__out.results = {};
for (const bad of ['9'.repeat(100), '2'.repeat(14)]) {
  globalThis.__out.results['numberToWords:over:' + bad.length] = attempt(() => w.numberToWords(bad));
  globalThis.__out.results['allWordifications:over:' + bad.length] = attempt(() => w.allWordifications(bad));
}
globalThis.__out.results['numberToWords:atLimit'] = attempt(() => w.numberToWords('2'.repeat(13)));
globalThis.__out.results['allWordifications:atLimit'] = attempt(() => w.allWordifications('2'.repeat(13)));
globalThis.__out.results['numberToWords:valid'] = attempt(() => w.numberToWords('9878724665'));
`;
vm.runInContext(probe, ctx);

const results = ctx.__out.results;
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
for (const len of [100, 14]) {
  for (const m of ['numberToWords', 'allWordifications']) {
    const r = results[m + ':over:' + len];
    check(m + ' over-limit ' + len + ' raises WordifierError stating 13',
      r.startsWith('WordifierError:') && r.includes('13'), r);
  }
}
check('at-limit numberToWords returns empty (no match), no throw',
  results['numberToWords:atLimit'] === 'ok:""', results['numberToWords:atLimit']);
check('at-limit allWordifications returns [], no throw',
  results['allWordifications:atLimit'] === 'ok:[]', results['allWordifications:atLimit']);
check('valid number still wordifies', results['numberToWords:valid'] === 'ok:"9878SCHOOL"', results['numberToWords:valid']);

if (failures.length) {
  console.error('FAIL\n' + failures.join('\n'));
  process.exit(1);
}
console.log('PASS all JS max-length scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_js_max_length_guard_raises_wordifier_error(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
