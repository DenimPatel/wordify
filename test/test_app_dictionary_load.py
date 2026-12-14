"""Dictionary-load behaviour for the web demo (assets/js/app.js).

No JS test runner exists in this repo, so this runs the real
trie.js + wordifier.js + app.js in Node's `vm` with a minimal DOM stub
and a controllable `fetch`. It covers issue #77: non-OK HTTP status,
fetch rejection, invalid JSON and non-array/partially-invalid payloads
must show a visible "dictionary failed to load" error on load (not only
console.error), while a valid payload keeps working
(9878724665 -> 9878SCHOOL), including submit-while-loading.
#138: the static Words->Number conversion must not wait for (or bail
on) the dictionary at all — failed/deferred fetch still converts
55PIZZA -> 5574992, while the Number panel keeps the #77 gate.
#151 (supersedes #77 for the Words panel only): #wordsError must carry
no dictionary-load message (and #wordsInput no aria-invalid) at load;
only the Number panel surfaces the load error.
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
    // Mimic real DOM: setting textContent updates innerHTML (escapeHtml relies on it).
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
    fetch: fetchImpl,
    setTimeout, clearTimeout,
    Event: class { constructor(type) { this.type = type; } },
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady; globalThis.__getWordifier = () => wordifier;', ctx);
  return { ctx, getEl };
}

const flush = () => new Promise(r => setTimeout(r, 30));
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function errState(el) { return 'text=' + JSON.stringify(el.textContent) + ' classes=' + JSON.stringify([...el._cls]); }

async function failureScenario(name, fetchImpl) {
  const { ctx, getEl } = makeContext(fetchImpl);
  let uncaught = null;
  try { await ctx.__ready; } catch (e) { uncaught = e; }
  await flush();
  check(name + ': dictionaryReady does not reject', !uncaught, String(uncaught));
  const numErr = getEl('numberError');
  const wordsErr = getEl('wordsError');
  check(name + ': #numberError visible on load',
    numErr.classList.contains('visible') && /dictionary failed to load/i.test(numErr.textContent), errState(numErr));
  check(name + ': #151 #wordsError has no dictionary-load error on load',
    !wordsErr.classList.contains('visible') && wordsErr.textContent === '' &&
    !/dictionary failed to load/i.test(wordsErr.textContent) &&
    getEl('wordsInput').getAttribute('aria-invalid') !== 'true', errState(wordsErr));
}

async function validScenario() {
  // Slow fetch: submit while loading must await dictionaryReady and succeed.
  const slowFetch = async () => {
    await new Promise(r => setTimeout(r, 30));
    return { ok: true, status: 200, json: async () => ['school', 'train', 'strain'] };
  };
  const { ctx, getEl } = makeContext(slowFetch);
  getEl('numberInput').value = '9878724665';
  const handler = getEl('numberForm').listeners['submit'][0];
  check('valid: submit handler registered', typeof handler === 'function', 'no submit listener');
  if (handler) {
    await handler({ preventDefault() {} });
  }
  await flush();
  const result = getEl('numberResult');
  check('valid: 9878724665 -> 9878SCHOOL', result.innerHTML.includes('9878SCHOOL'), result.innerHTML);
  const numErr = getEl('numberError');
  check('valid: no load error shown', !numErr.classList.contains('visible'), errState(numErr));
  // #138 criterion 3: loaded-dictionary words conversion unchanged.
  getEl('wordsInput').value = '55PIZZA';
  const wordsHandler = getEl('wordsForm').listeners['submit'][0];
  check('valid: words submit handler registered', typeof wordsHandler === 'function', 'no submit listener');
  if (wordsHandler) await wordsHandler({ preventDefault() {} });
  check('valid: words 55PIZZA -> 5574992', getEl('wordsResult').innerHTML.includes('5574992'), getEl('wordsResult').innerHTML);
  check('valid: words no error shown',
    !getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent === '',
    errState(getEl('wordsError')));
}

async function settleWithin(handlerPromise, label) {
  return Promise.race([
    handlerPromise.then(() => 'settled'),
    new Promise((r) => setTimeout(() => r('timeout'), 1000)).then((v) => v),
  ]).then((v) => { check(label + ': settles before dictionary resolves', v === 'settled', v); return v; });
}

async function failedFetchWordsScenario() {
  // #138 criterion 1: fetch rejecting. Words->number is static (no Trie),
  // so it must convert and clear the load error; the Number panel in the
  // same scenario must still show the dictionary-load error.
  const { ctx, getEl } = makeContext(async () => { throw new Error('network failure'); });
  let uncaught = null;
  try { await ctx.__ready; } catch (e) { uncaught = e; }
  await flush();
  check('failed-fetch words: dictionaryReady does not reject', !uncaught, String(uncaught));
  check('failed-fetch words: no dictionary-load error in #wordsError at load (#151)',
    !getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent === '' &&
    !/dictionary failed to load/i.test(getEl('wordsError').textContent) &&
    getEl('wordsInput').getAttribute('aria-invalid') !== 'true',
    errState(getEl('wordsError')));
  getEl('wordsInput').value = '55PIZZA';
  const wordsHandler = getEl('wordsForm').listeners['submit'][0];
  check('failed-fetch words: submit handler registered', typeof wordsHandler === 'function', 'no submit listener');
  if (wordsHandler) await wordsHandler({ preventDefault() {} });
  check('failed-fetch words: 55PIZZA -> 5574992', getEl('wordsResult').innerHTML.includes('5574992'), getEl('wordsResult').innerHTML);
  check('failed-fetch words: wordsError cleared (no dictionary-load message)',
    !getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent === '',
    errState(getEl('wordsError')));
  // Same scenario, Number panel keeps its dictionary gate (#77).
  getEl('numberInput').value = '9878724665';
  const numHandler = getEl('numberForm').listeners['submit'][0];
  if (numHandler) await numHandler({ preventDefault() {} });
  check('failed-fetch number: dictionary-load error still shown',
    getEl('numberError').classList.contains('visible') && /dictionary failed to load/i.test(getEl('numberError').textContent),
    errState(getEl('numberError')));
  check('failed-fetch number: result empty', getEl('numberResult').innerHTML === '', getEl('numberResult').innerHTML);
}

async function deferredFetchScenario() {
  // #138 criterion 2: with a deferred (never-yet-resolved) fetch, words
  // conversion completes before the fetch resolves; the Number panel
  // still awaits the dictionary, then succeeds once it resolves.
  let resolveFetch = null;
  let fetchSettled = false;
  const deferred = new Promise((res) => { resolveFetch = res; });
  const fetchImpl = () => deferred.then((v) => { fetchSettled = true; return v; });
  const { getEl } = makeContext(fetchImpl);
  const wordsHandler = getEl('wordsForm').listeners['submit'][0];
  check('deferred: words submit handler registered', typeof wordsHandler === 'function', 'no submit listener');
  // #76 validation order preserved, without any dictionary wait:
  // digits-only and café errors still fail fast pre-fetch.
  getEl('wordsInput').value = '123';
  getEl('wordsResult').innerHTML = 'STALE';
  if (wordsHandler) await settleWithin(wordsHandler({ preventDefault() {} }), 'deferred digits-only');
  check("deferred digits-only #76: error visible, no result",
    getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent.trim() !== '' &&
    getEl('wordsResult').innerHTML === '', errState(getEl('wordsError')) + ' ' + getEl('wordsResult').innerHTML);
  getEl('wordsInput').value = 'café';
  if (wordsHandler) await settleWithin(wordsHandler({ preventDefault() {} }), 'deferred café');
  check('deferred café #76/#69/#175: Unsupported error, preview chip only, no result',
    getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent.includes('Unsupported') &&
    getEl('wordsResult').innerHTML.startsWith('<button') &&
    getEl('wordsResult').innerHTML.includes('data-ascii-value="cafe"'), errState(getEl('wordsError')) + ' ' + getEl('wordsResult').innerHTML);
  check('deferred: fetch still pending after invalid words submits', !fetchSettled, String(fetchSettled));
  // Valid static conversion renders before the fetch resolves.
  getEl('wordsInput').value = '55PIZZA';
  if (wordsHandler) await settleWithin(wordsHandler({ preventDefault() {} }), 'deferred valid words');
  check('deferred words: 55PIZZA -> 5574992 before fetch resolves',
    getEl('wordsResult').innerHTML.includes('5574992') && !fetchSettled,
    getEl('wordsResult').innerHTML + ' fetchSettled=' + fetchSettled);
  check('deferred words: wordsError cleared',
    !getEl('wordsError').classList.contains('visible') && getEl('wordsError').textContent === '',
    errState(getEl('wordsError')));
  // Number panel still awaits the dictionary.
  getEl('numberInput').value = '9878724665';
  getEl('numberResult').innerHTML = '';
  const numHandler = getEl('numberForm').listeners['submit'][0];
  check('deferred: number submit handler registered', typeof numHandler === 'function', 'no submit listener');
  let numSettled = false;
  const numPromise = numHandler ? numHandler({ preventDefault() {} }).then(() => { numSettled = true; }) : Promise.resolve();
  await flush();
  check('deferred number: still awaiting dictionary (not settled, no result)',
    !numSettled && getEl('numberResult').innerHTML === '',
    'settled=' + numSettled + ' result=' + getEl('numberResult').innerHTML);
  resolveFetch({ ok: true, status: 200, json: async () => ['school', 'train', 'strain'] });
  await numPromise;
  await flush();
  check('deferred number: 9878724665 -> 9878SCHOOL after fetch resolves',
    getEl('numberResult').innerHTML.includes('9878SCHOOL'), getEl('numberResult').innerHTML);
}

(async () => {
  await failureScenario('http404', async () => ({
    ok: false, status: 404,
    json: async () => { throw new SyntaxError('Unexpected token < in JSON'); },
  }));
  await failureScenario('network', async () => { throw new Error('network failure'); });
  await failureScenario('invalidJson', async () => ({
    ok: true, status: 200,
    json: async () => { throw new SyntaxError('Unexpected end of JSON input'); },
  }));
  await failureScenario('objectPayload', async () => ({
    ok: true, status: 200, json: async () => ({}),
  }));
  await failureScenario('partiallyInvalid', async () => ({
    ok: true, status: 200, json: async () => ['school', 42, null],
  }));
  await failureScenario('emptyArray', async () => ({
    ok: true, status: 200, json: async () => [],
  }));
  await validScenario();
  await failedFetchWordsScenario();
  await deferredFetchScenario();

  if (failures.length) {
    console.error('FAIL\n' + failures.join('\n'));
    process.exit(1);
  }
  console.log('PASS all dictionary-load scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_dictionary_load_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
