"""JS short-input errors for the wordifier port (assets/js/wordifier.js), #70.

No JS test runner exists, so this runs the real trie.js + wordifier.js
in Node's vm (following test_trie_js_backtick.py). Mirrors the Python
policy: number inputs cleaning to <3 chars raise WordifierError for
numberToWords/allWordifications, wordsToNumber('') raises
WordifierError, a legitimate no-match still returns ''/[], and
findAllCombinations('') raises WordifierError (never silent).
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
for (const bad of ['', '1', '12', 'ab', '---']) {
  globalThis.__out.results['numberToWords:' + bad] = attempt(() => w.numberToWords(bad));
  globalThis.__out.results['allWordifications:' + bad] = attempt(() => w.allWordifications(bad));
}
globalThis.__out.results['wordsToNumber:empty'] = attempt(() => Wordifier.wordsToNumber(''));
globalThis.__out.results['wordsToNumber:A'] = attempt(() => Wordifier.wordsToNumber('A'));
globalThis.__out.results['findAllCombinations:empty'] = attempt(() => findAllCombinations(''));
globalThis.__out.results['numberToWords:2222'] = attempt(() => w.numberToWords('2222'));
globalThis.__out.results['allWordifications:2222'] = attempt(() => w.allWordifications('2222'));
globalThis.__out.results['numberToWords:valid'] = attempt(() => w.numberToWords('9878724665'));
`;
vm.runInContext(probe, ctx);

const results = ctx.__out.results;
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
for (const bad of ['', '1', '12', 'ab', '---']) {
  check('numberToWords ' + JSON.stringify(bad) + ' raises WordifierError',
    results['numberToWords:' + bad].startsWith('WordifierError:'), results['numberToWords:' + bad]);
  check('allWordifications ' + JSON.stringify(bad) + ' raises WordifierError',
    results['allWordifications:' + bad].startsWith('WordifierError:'), results['allWordifications:' + bad]);
}
check('wordsToNumber empty raises WordifierError',
  results['wordsToNumber:empty'].startsWith('WordifierError:'), results['wordsToNumber:empty']);
check('wordsToNumber A still converts', results['wordsToNumber:A'] === 'ok:"2"', results['wordsToNumber:A']);
check('findAllCombinations empty raises WordifierError',
  results['findAllCombinations:empty'].startsWith('WordifierError:'), results['findAllCombinations:empty']);
check('legitimate no-match numberToWords returns empty string',
  results['numberToWords:2222'] === 'ok:""', results['numberToWords:2222']);
check('legitimate no-match allWordifications returns []',
  results['allWordifications:2222'] === 'ok:[]', results['allWordifications:2222']);
check('valid number still wordifies', results['numberToWords:valid'] === 'ok:"9878SCHOOL"', results['numberToWords:valid']);

if (failures.length) {
  console.error('FAIL\n' + failures.join('\n'));
  process.exit(1);
}
console.log('PASS all JS short-input scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_js_short_number_inputs_raise_wordifier_error(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
