"""JS non-string input errors for the wordifier port, #71.

Runs the real trie.js + wordifier.js in Node's vm (as in
test_wordifier_short_inputs_js.py). Mirrors the Python TypeError
policy with WordifierError (coherent with #70/#73): numberToWords /
allWordifications / wordsToNumber raise WordifierError naming the
expected string for null/undefined/number/object inputs, while ''
keeps its #70 WordifierError and valid str inputs are unchanged.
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
const badInputs = [['null', null], ['undefined', undefined], ['number123', 123], ['object', {}], ['array', []]];
badInputs.forEach(([label, bad], i) => {
  globalThis.__out.results['numberToWords:' + i] = attempt(() => w.numberToWords(bad));
  globalThis.__out.results['allWordifications:' + i] = attempt(() => w.allWordifications(bad));
  globalThis.__out.results['wordsToNumber:' + i] = attempt(() => Wordifier.wordsToNumber(bad));
});
globalThis.__out.results['stringToNumber:null'] = attempt(() => stringToNumber(null));
globalThis.__out.results['removeNonAlphaNumeric:123'] = attempt(() => removeNonAlphaNumeric(123));
globalThis.__out.results['wordsToNumber:empty'] = attempt(() => Wordifier.wordsToNumber(''));
globalThis.__out.results['numberToWords:valid'] = attempt(() => w.numberToWords('9878724665'));
globalThis.__out.results['wordsToNumber:valid'] = attempt(() => Wordifier.wordsToNumber('55PIZZA'));
`;
vm.runInContext(probe, ctx);

const results = ctx.__out.results;
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
const labels = ['null', 'undefined', 'number123', 'object', 'array'];
labels.forEach((label, i) => {
  for (const m of ['numberToWords', 'allWordifications', 'wordsToNumber']) {
    const r = results[m + ':' + i];
    check(m + ' ' + label + ' raises WordifierError naming string, no raw leak',
      r.startsWith('WordifierError:') && r.includes('must be a string') &&
      !r.includes('Cannot read properties') && !r.includes('is not a function') && !r.includes('not iterable'), r);
  }
});
check('stringToNumber null raises WordifierError naming string',
  results['stringToNumber:null'].startsWith('WordifierError:') && results['stringToNumber:null'].includes('must be a string'),
  results['stringToNumber:null']);
check('removeNonAlphaNumeric 123 raises WordifierError naming string',
  results['removeNonAlphaNumeric:123'].startsWith('WordifierError:') && results['removeNonAlphaNumeric:123'].includes('must be a string'),
  results['removeNonAlphaNumeric:123']);
check('wordsToNumber empty keeps #70 WordifierError',
  results['wordsToNumber:empty'] === 'WordifierError: Cannot convert an empty string to a number.',
  results['wordsToNumber:empty']);
check('valid number still wordifies', results['numberToWords:valid'] === 'ok:"9878SCHOOL"', results['numberToWords:valid']);
check('valid words still convert', results['wordsToNumber:valid'] === 'ok:"5574992"', results['wordsToNumber:valid']);

if (failures.length) {
  console.error('FAIL\n' + failures.join('\n'));
  process.exit(1);
}
console.log('PASS all JS non-string-input scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_js_non_string_inputs_raise_wordifier_error(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
