"""Empty-submit behaviour for the web demo (assets/js/app.js).

No JS test runner exists in this repo, so this runs the real
trie.js + wordifier.js + app.js in Node's `vm` with a minimal DOM stub
and a valid fetch, following test_app_dictionary_load.py. It covers
issue #75: an empty/whitespace submit must clear the stale result and
show a visible error in both panels (not silently return), and a
subsequent valid submit must restore the result and clear the error.
Also covers #101: an over-limit (cleaned >13) number submit must show
the limit error fast and clear stale results without waiting on the
dictionary fetch, while punctuation-heavy valid input (raw >13,
cleaned <=13) still works. Also covers #69: a non-ASCII letter in
Words -> Number shows the Unsupported-character error, clears stale
results, and never renders a pass-through result such as '223é'.
Also covers #76: demo-level Words -> Number validation rejects
digits/symbols-only input and characters outside
letters/digits/space/'()'-'/'.' with an error in #wordsError and no
result, valid cases (55PIZZA/55pizza/18-SUPPORT) convert unchanged,
and the submit handler never propagates a conversion exception.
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
const trieSrc = fs.readFileSync(path.join(repo, 'assets/js/trie.js'), 'utf8');
const wordifierSrc = fs.readFileSync(path.join(repo, 'assets/js/wordifier.js'), 'utf8');
const appSrc = fs.readFileSync(path.join(repo, 'assets/js/app.js'), 'utf8');

class El {
  constructor(id) {
    this.id = id;
    this.listeners = {};
    this._cls = new Set();
    this.innerHTML = '';
    this.value = '';
    this.dataset = {};
    this.style = {};
    let _text = '';
    Object.defineProperty(this, 'textContent', {
      get: () => _text,
      set: (v) => {
        _text = String(v);
        this.innerHTML = _text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      },
    });
    const cls = this._cls;
    this.classList = {
      add: (...c) => c.forEach(x => cls.add(x)),
      remove: (...c) => c.forEach(x => cls.delete(x)),
      toggle: (c, force) => { if (force === true) cls.add(c); else if (force === false) cls.delete(c); else cls.has(c) ? cls.delete(c) : cls.add(c); },
      contains: (c) => cls.has(c),
    };
  }
  addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); }
  setAttribute(k, v) { (this.attrs = this.attrs || {})[k] = String(v); }
  getAttribute(k) { return this.attrs && k in this.attrs ? this.attrs[k] : null; }
  contains(other) { return other === this; }
  focus() {}
  querySelectorAll() { return []; }
  querySelector() { return null; }
  closest() { return null; }
  dispatchEvent() { return true; }
  requestSubmit() {}
}

function makeContext(fetchImpl) {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const ctx = {
    document: {
      getElementById: getEl,
      addEventListener: () => {},
      querySelectorAll: () => [],
      querySelector: () => null,
      createElement: () => new El('div'),
    },
    window: { matchMedia: () => ({ matches: true }) },
    console: { error: () => {}, log: () => {}, warn: () => {} },
    fetch: fetchImpl || (async () => ({
      ok: true, status: 200,
      json: async () => ['school', 'train', 'strain', 'pizza'],
    })),
    setTimeout, clearTimeout,
    Event: class { constructor(type) { this.type = type; } },
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady;', ctx);
  return { ctx, getEl };
}

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function errState(el) { return 'text=' + JSON.stringify(el.textContent) + ' classes=' + JSON.stringify([...el._cls]); }

async function submit(getEl, formId, inputId, value) {
  getEl(inputId).value = value;
  const handler = getEl(formId).listeners['submit'][0];
  check(formId + ': submit handler registered', typeof handler === 'function', 'no submit listener');
  if (handler) await handler({ preventDefault() {} });
}

(async () => {
  const { ctx, getEl } = makeContext();
  await ctx.__ready;

  // Number -> Words: valid submit shows a result.
  await submit(getEl, 'numberForm', 'numberInput', '9878724665');
  check('number valid: result shown',
    getEl('numberResult').innerHTML.includes('9878SCHOOL'), getEl('numberResult').innerHTML);

  // Empty submit clears the stale result and shows an error.
  await submit(getEl, 'numberForm', 'numberInput', '');
  check('number empty: result cleared',
    getEl('numberResult').innerHTML === '', JSON.stringify(getEl('numberResult').innerHTML));
  check('number empty: error visible',
    getEl('numberError').classList.contains('visible') && getEl('numberError').textContent.trim() !== '',
    errState(getEl('numberError')));

  // Valid submit again restores the result and clears the error.
  await submit(getEl, 'numberForm', 'numberInput', '9878724665');
  check('number valid-again: result restored',
    getEl('numberResult').innerHTML.includes('9878SCHOOL'), getEl('numberResult').innerHTML);
  check('number valid-again: error cleared',
    !getEl('numberError').classList.contains('visible') && getEl('numberError').textContent === '',
    errState(getEl('numberError')));

  // Invalid number submits (#74): friendly digits guidance, no raw
  // JS internals in the error text, and the result area is cleared.
  for (const bad of ['abcdefgh', '987872466X', '987_872_4665', 'café']) {
    await submit(getEl, 'numberForm', 'numberInput', bad);
    check('number invalid ' + bad + ': result cleared',
      getEl('numberResult').innerHTML === '', JSON.stringify(getEl('numberResult').innerHTML));
    check('number invalid ' + bad + ': digits guidance without iterable leak',
      getEl('numberError').classList.contains('visible') &&
      getEl('numberError').textContent.includes('digits only') &&
      !getEl('numberError').textContent.includes('iterable'),
      errState(getEl('numberError')));
  }

  // 0/1 after the prefix keeps its specific user-safe message (#74.2).
  await submit(getEl, 'numberForm', 'numberInput', '9871054665');
  check('number 0/1: result cleared',
    getEl('numberResult').innerHTML === '', JSON.stringify(getEl('numberResult').innerHTML));
  check('number 0/1: specific message displayed',
    getEl('numberError').classList.contains('visible') &&
    getEl('numberError').textContent.includes('cannot contain 0 or 1') &&
    !getEl('numberError').textContent.includes('iterable'),
    errState(getEl('numberError')));

  // Punctuation valid flow unchanged (#74.3).
  await submit(getEl, 'numberForm', 'numberInput', '(987) 872-4665');
  check('number punctuation: result shown',
    getEl('numberResult').innerHTML.includes('9878SCHOOL'), getEl('numberResult').innerHTML);
  check('number punctuation: error cleared',
    !getEl('numberError').classList.contains('visible') && getEl('numberError').textContent === '',
    errState(getEl('numberError')));

  // Whitespace-only submit behaves like empty.
  await submit(getEl, 'numberForm', 'numberInput', '   ');
  check('number whitespace: result cleared',
    getEl('numberResult').innerHTML === '', JSON.stringify(getEl('numberResult').innerHTML));
  check('number whitespace: error visible',
    getEl('numberError').classList.contains('visible') && getEl('numberError').textContent.trim() !== '',
    errState(getEl('numberError')));

  // Words -> Number: valid submit shows a result.
  await submit(getEl, 'wordsForm', 'wordsInput', '55PIZZA');
  check('words valid: result shown',
    getEl('wordsResult').innerHTML.includes('5574992'), getEl('wordsResult').innerHTML);

  // Empty submit clears the stale result and shows an error.
  await submit(getEl, 'wordsForm', 'wordsInput', '');
  check('words empty: result cleared',
    getEl('wordsResult').innerHTML === '', JSON.stringify(getEl('wordsResult').innerHTML));
  check('words empty: error visible',
    getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent.trim() !== '',
    errState(getEl('wordsError')));

  // Valid submit again restores the result and clears the error.
  await submit(getEl, 'wordsForm', 'wordsInput', '55PIZZA');
  check('words valid-again: result restored',
    getEl('wordsResult').innerHTML.includes('5574992'), getEl('wordsResult').innerHTML);
  check('words valid-again: error cleared',
    !getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent === '',
    errState(getEl('wordsError')));

  // #69: non-ASCII letters in Words -> Number show the friendly
  // Unsupported-character error (not '223é') and clear stale result.
  // #175: the result region now holds only the ASCII preview chip
  // (no converted pass-through markup), still clearing stale content.
  for (const [bad, ch, stripped] of [['café', 'é', 'cafe'], ['É', 'É', 'E'], ['naïve', 'ï', 'naive']]) {
    getEl('wordsResult').innerHTML = 'STALE';
    await submit(getEl, 'wordsForm', 'wordsInput', bad);
    check('words non-ascii ' + bad + ': preview chip only, no pass-through',
      getEl('wordsResult').innerHTML.startsWith('<button') &&
      getEl('wordsResult').innerHTML.includes('data-ascii-value="' + stripped + '"') &&
      !getEl('wordsResult').innerHTML.includes('223é') &&
      !getEl('wordsResult').innerHTML.includes('result-number'),
      JSON.stringify(getEl('wordsResult').innerHTML));
    check('words non-ascii ' + bad + ': Unsupported error naming char',
      getEl('wordsError').classList.contains('visible') &&
      getEl('wordsError').textContent.includes('Unsupported') &&
      getEl('wordsError').textContent.includes(ch),
      errState(getEl('wordsError')));
  }
  await submit(getEl, 'wordsForm', 'wordsInput', '55PIZZA');
  check('words valid-after-non-ascii: result restored, error cleared',
    getEl('wordsResult').innerHTML.includes('5574992') &&
    !getEl('wordsError').classList.contains('visible') &&
    getEl('wordsError').textContent === '',
    getEl('wordsResult').innerHTML + ' ' + errState(getEl('wordsError')));

  // Whitespace-only submit behaves like empty.
  await submit(getEl, 'wordsForm', 'wordsInput', ' \t ');
  check('words whitespace: result cleared',
    getEl('wordsResult').innerHTML === '', JSON.stringify(getEl('wordsResult').innerHTML));
  check('words whitespace: error visible',
    getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent.trim() !== '',
    errState(getEl('wordsError')));

  // #76: demo-level Words -> Number validation. Digits/symbols-only
  // input and any character outside letters/digits/space/'()'-'/'.'
  // shows an error and clears any stale result. (Non-ASCII letters are
  // deliberately absent here: #69's library rejection, exercised above,
  // still owns café/É/naïve and shows its Unsupported message.)
  for (const bad of ['123', '---', '!!!', '55-PIZZA!', '55_PIZZA', '(123)', '...', '55<svg>']) {
    getEl('wordsResult').innerHTML = 'STALE';
    await submit(getEl, 'wordsForm', 'wordsInput', bad);
    check('words invalid #76 ' + bad + ': result cleared',
      getEl('wordsResult').innerHTML === '', JSON.stringify(getEl('wordsResult').innerHTML));
    check('words invalid #76 ' + bad + ': error visible',
      getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent.trim() !== '',
      errState(getEl('wordsError')));
  }

  // #76 criterion 3: valid cases convert exactly as before.
  for (const [good, expected] of [
    ['55PIZZA', '5574992'],
    ['55pizza', '5574992'],
    ['18-SUPPORT', '18-7877678'],
    ['(55) PIZZA', '(55) 74992'],
    ['55.PIZZA', '55.74992'],
    [' 55PIZZA ', '5574992'],
  ]) {
    await submit(getEl, 'wordsForm', 'wordsInput', good);
    check('words valid #76 ' + JSON.stringify(good) + ': result',
      getEl('wordsResult').innerHTML.includes(expected), getEl('wordsResult').innerHTML);
    check('words valid #76 ' + JSON.stringify(good) + ': error cleared',
      !getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent === '',
      errState(getEl('wordsError')));
  }

  // #76 criterion 2: handler exception safety. A conversion throwing a
  // non-WordifierError must not propagate out of the handler, must
  // clear the stale result, and must not leak the raw error text.
  getEl('wordsResult').innerHTML = 'STALE';
  vm.runInContext("globalThis.__origW2N = Wordifier.wordsToNumber; Wordifier.wordsToNumber = () => { throw new Error('boom-secret-detail'); };", ctx);
  let threw = null;
  try { await submit(getEl, 'wordsForm', 'wordsInput', '55PIZZA'); } catch (e) { threw = e; }
  vm.runInContext("Wordifier.wordsToNumber = globalThis.__origW2N;", ctx);
  check('words throw #76: handler does not propagate', !threw, String(threw));
  check('words throw #76: result cleared',
    getEl('wordsResult').innerHTML === '', JSON.stringify(getEl('wordsResult').innerHTML));
  check('words throw #76: friendly error without leak',
    getEl('wordsError').classList.contains('visible') &&
    getEl('wordsError').textContent.trim() !== '' &&
    !getEl('wordsError').textContent.includes('boom-secret'),
    errState(getEl('wordsError')));

  // #76 criterion 2 (continued): a non-string input value must not make
  // the handler throw (e.g. on .trim()); it shows the friendly error.
  for (const badValue of [null, 123]) {
    getEl('wordsResult').innerHTML = 'STALE';
    threw = null;
    try { await submit(getEl, 'wordsForm', 'wordsInput', badValue); } catch (e) { threw = e; }
    check('words non-string #76 ' + String(badValue) + ': handler does not propagate', !threw, String(threw));
    check('words non-string #76 ' + String(badValue) + ': result cleared, error visible',
      getEl('wordsResult').innerHTML === '' &&
      getEl('wordsError').classList.contains('visible') &&
      getEl('wordsError').textContent.trim() !== '',
      JSON.stringify(getEl('wordsResult').innerHTML) + ' ' + errState(getEl('wordsError')));
  }
  await submit(getEl, 'wordsForm', 'wordsInput', '55PIZZA');
  check('words valid-after-throw #76: result restored, error cleared',
    getEl('wordsResult').innerHTML.includes('5574992') &&
    !getEl('wordsError').classList.contains('visible') &&
    getEl('wordsError').textContent === '',
    getEl('wordsResult').innerHTML + ' ' + errState(getEl('wordsError')));

  // #101 long number: cleaned length over the 13 limit shows the limit
  // error fast, clears stale results, and stays usable afterwards.
  getEl('numberResult').innerHTML = 'STALE';
  const longZero = Date.now();
  await submit(getEl, 'numberForm', 'numberInput', '9'.repeat(30));
  check('number long: settles under 1s', Date.now() - longZero < 1000,
    String(Date.now() - longZero) + 'ms');
  check('number long: error visible stating 13',
    getEl('numberError').classList.contains('visible') &&
    getEl('numberError').textContent.includes('13'),
    errState(getEl('numberError')));
  check('number long: result cleared',
    getEl('numberResult').innerHTML === '', JSON.stringify(getEl('numberResult').innerHTML));

  // Cleaned (not raw) length governs: punctuation-heavy over-limit input
  // errors, while punctuation-heavy valid input still wordifies.
  await submit(getEl, 'numberForm', 'numberInput', '(999) 999-9999 9999');
  check('number long-punctuated: error visible stating 13',
    getEl('numberError').classList.contains('visible') &&
    getEl('numberError').textContent.includes('13'),
    errState(getEl('numberError')));
  await submit(getEl, 'numberForm', 'numberInput', '(987) 872-4665');
  check('number punctuated-valid-again: result shown',
    getEl('numberResult').innerHTML.includes('9878SCHOOL'), getEl('numberResult').innerHTML);
  check('number punctuated-valid-again: error cleared',
    !getEl('numberError').classList.contains('visible') && getEl('numberError').textContent === '',
    errState(getEl('numberError')));

  // #101 pending dictionary: the long-input error must not be stuck
  // behind `await dictionaryReady` (pre-fix the submit handler never
  // settled and no error was shown while the fetch was pending).
  const pending = makeContext(() => new Promise(() => {}));
  pending.getEl('numberResult').innerHTML = 'STALE';
  pending.getEl('numberInput').value = '9'.repeat(30);
  const pendingHandler = pending.getEl('numberForm').listeners['submit'][0];
  check('number long pending-dict: submit handler registered',
    typeof pendingHandler === 'function', 'no submit listener');
  if (pendingHandler) {
    const settled = await Promise.race([
      pendingHandler({ preventDefault() {} }).then(() => 'settled'),
      new Promise((r) => setTimeout(() => r('timeout'), 1000)),
    ]);
    check('number long pending-dict: settles under 1s', settled === 'settled', settled);
  }
  check('number long pending-dict: error visible stating 13',
    pending.getEl('numberError').classList.contains('visible') &&
    pending.getEl('numberError').textContent.includes('13'),
    errState(pending.getEl('numberError')));
  check('number long pending-dict: result cleared',
    pending.getEl('numberResult').innerHTML === '', JSON.stringify(pending.getEl('numberResult').innerHTML));

  // #76: invalid Words input fails fast (pure demo-level validation)
  // without waiting on a pending dictionary fetch.
  const pendingWords = makeContext(() => new Promise(() => {}));
  pendingWords.getEl('wordsResult').innerHTML = 'STALE';
  pendingWords.getEl('wordsInput').value = '123';
  const pendingWordsHandler = pendingWords.getEl('wordsForm').listeners['submit'][0];
  check('words invalid pending-dict #76: submit handler registered',
    typeof pendingWordsHandler === 'function', 'no submit listener');
  if (pendingWordsHandler) {
    const settledW = await Promise.race([
      pendingWordsHandler({ preventDefault() {} }).then(() => 'settled'),
      new Promise((r) => setTimeout(() => r('timeout'), 1000)),
    ]);
    check('words invalid pending-dict #76: settles under 1s', settledW === 'settled', settledW);
  }
  check('words invalid pending-dict #76: error visible',
    pendingWords.getEl('wordsError').classList.contains('visible') &&
    pendingWords.getEl('wordsError').textContent.trim() !== '',
    errState(pendingWords.getEl('wordsError')));
  check('words invalid pending-dict #76: result cleared',
    pendingWords.getEl('wordsResult').innerHTML === '', JSON.stringify(pendingWords.getEl('wordsResult').innerHTML));

  if (failures.length) {
    console.error('FAIL\n' + failures.join('\n'));
    process.exit(1);
  }
  console.log('PASS all empty-submit scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_empty_submit_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    # #101 UX: the demo hint itself states the limit up front, so visitors
    # learn it before submitting (index.html #numberHint).
    hint = (ROOT / "index.html").read_text(encoding="utf-8").split(
        'id="numberHint"')[1].split("</p>")[0]
    assert "13" in hint, hint
    # #76 UX: the words hint itself states the at-least-one-letter rule
    # up front, so visitors learn it before submitting (index.html).
    words_hint = (ROOT / "index.html").read_text(encoding="utf-8").split(
        'id="wordsHint"')[1].split("</p>")[0]
    assert "at least one letter" in words_hint, words_hint
