"""Empty-submit behaviour for the web demo (assets/js/app.js).

No JS test runner exists in this repo, so this runs the real
trie.js + wordifier.js + app.js in Node's `vm` with a minimal DOM stub
and a valid fetch, following test_app_dictionary_load.py. It covers
issue #75: an empty/whitespace submit must clear the stale result and
show a visible error in both panels (not silently return), and a
subsequent valid submit must restore the result and clear the error.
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

function makeContext() {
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
    fetch: async () => ({
      ok: true, status: 200,
      json: async () => ['school', 'train', 'strain', 'pizza'],
    }),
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

  // Whitespace-only submit behaves like empty.
  await submit(getEl, 'wordsForm', 'wordsInput', ' \t ');
  check('words whitespace: result cleared',
    getEl('wordsResult').innerHTML === '', JSON.stringify(getEl('wordsResult').innerHTML));
  check('words whitespace: error visible',
    getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent.trim() !== '',
    errState(getEl('wordsError')));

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
