"""JS short-input errors for the wordifier port (assets/js/wordifier.js), #70.

No JS test runner exists, so this runs the real trie.js + wordifier.js
in Node's vm (following test_trie_js_backtick.py). Mirrors the Python
policy: number inputs cleaning to <3 chars raise WordifierError for
numberToWords/allWordifications, wordsToNumber('') raises
WordifierError, a legitimate no-match still returns ''/[], and
findAllCombinations('') raises WordifierError (never silent).
Also covers #74: non-digit number inputs (letters, '_', non-ASCII)
raise a user-safe WordifierError with digits-only guidance — never a
raw TypeError such as 'ans is not iterable' — while the specific
0/1-after-prefix WordifierError message is preserved verbatim.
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
const badInputs = ['', '1', '12', 'ab', '---', 'abcdefgh', 'HELLO24', 'abc', '987872466X', '987_872_4665', 'café', '²³4567', '٩٨٧٨٧٢٤٦٦٥', '９８７８７２４６６５', '987872466é'];
for (const bad of badInputs) {
  globalThis.__out.results['numberToWords:' + bad] = attempt(() => w.numberToWords(bad));
  globalThis.__out.results['allWordifications:' + bad] = attempt(() => w.allWordifications(bad));
}
globalThis.__out.results['wordsToNumber:empty'] = attempt(() => Wordifier.wordsToNumber(''));
globalThis.__out.results['wordsToNumber:A'] = attempt(() => Wordifier.wordsToNumber('A'));
globalThis.__out.results['findAllCombinations:empty'] = attempt(() => findAllCombinations(''));
for (const bad of ['ab', '80', '8X', 'X']) {
  globalThis.__out.results['findAllCombinations:' + bad] = attempt(() => findAllCombinations(bad));
}
globalThis.__out.results['numberToWords:zeroOne'] = attempt(() => w.numberToWords('9871054665'));
globalThis.__out.results['numberToWords:2222'] = attempt(() => w.numberToWords('2222'));
globalThis.__out.results['allWordifications:2222'] = attempt(() => w.allWordifications('2222'));
globalThis.__out.results['numberToWords:valid'] = attempt(() => w.numberToWords('9878724665'));
`;
vm.runInContext(probe, ctx);

const results = ctx.__out.results;
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
const badInputs = ['', '1', '12', 'ab', '---', 'abcdefgh', 'HELLO24', 'abc', '987872466X', '987_872_4665', 'café', '²³4567', '٩٨٧٨٧٢٤٦٦٥', '９８７８７２４６６５', '987872466é'];
for (const bad of badInputs) {
  check('numberToWords ' + JSON.stringify(bad) + ' raises WordifierError',
    results['numberToWords:' + bad].startsWith('WordifierError:'), results['numberToWords:' + bad]);
  check('allWordifications ' + JSON.stringify(bad) + ' raises WordifierError',
    results['allWordifications:' + bad].startsWith('WordifierError:'), results['allWordifications:' + bad]);
  check('no raw TypeError leak for ' + JSON.stringify(bad),
    !results['numberToWords:' + bad].includes('iterable') && !results['allWordifications:' + bad].includes('iterable'),
    results['numberToWords:' + bad] + ' / ' + results['allWordifications:' + bad]);
}
check('letters show digits-only guidance',
  results['numberToWords:abcdefgh'].includes('digits only'), results['numberToWords:abcdefgh']);
check('0/1-after-prefix message preserved',
  results['numberToWords:zeroOne'] === "WordifierError: Digits after the first two cannot contain 0 or 1. (found '1' at cleaned position 4 of '9871054665')",
  results['numberToWords:zeroOne']);
for (const bad of ['ab', '80', '8X', 'X']) {
  check('findAllCombinations ' + JSON.stringify(bad) + ' raises WordifierError without iterable leak',
    results['findAllCombinations:' + bad].startsWith('WordifierError:') &&
    !results['findAllCombinations:' + bad].includes('iterable'),
    results['findAllCombinations:' + bad]);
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
