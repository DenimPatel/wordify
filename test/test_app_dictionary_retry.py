"""Dictionary retry button after a failed load (#159)."""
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
    this.id = id; this.listeners = {}; this._cls = new Set();
    this.innerHTML = ''; this.value = ''; this.dataset = {}; this.style = {};
    this.hidden = true;
    let _text = '';
    Object.defineProperty(this, 'textContent', {
      get: () => _text,
      set: (v) => { _text = String(v); this.innerHTML = _text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); },
    });
    const cls = this._cls;
    this.classList = {
      add: (...c) => c.forEach(x => cls.add(x)),
      remove: (...c) => c.forEach(x => cls.delete(x)),
      toggle: (c, force) => { if (force === true) cls.add(c); else if (force === false) cls.delete(c); else cls.has(c) ? cls.delete(c) : cls.add(c); },
      contains: (c) => cls.has(c),
    };
  }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  setAttribute(k, v) { (this.attrs = this.attrs || {})[k] = String(v); }
  getAttribute(k) { return this.attrs && k in this.attrs ? this.attrs[k] : null; }
  contains(o) { return o === this; }
  focus() {}
  querySelectorAll() { return []; }
  querySelector() { return null; }
  closest() { return null; }
  dispatchEvent() { return true; }
  requestSubmit() {}
}
const byId = new Map();
const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
let fetchCalls = 0;
const ctx = {
  document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
  window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
  console: { error: () => {}, log: console.log, warn: () => {} },
  fetch: async () => {
    fetchCalls++;
    if (fetchCalls === 1) return { ok: false, status: 500, json: async () => [] };
    return { ok: true, status: 200, json: async () => ['school', 'train', 'strain'] };
  },
  setTimeout, clearTimeout,
  Event: class { constructor(t) { this.type = t; } },
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(trieSrc, ctx);
vm.runInContext(wordifierSrc, ctx);
vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady;', ctx);

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
const tick = () => new Promise(r => setTimeout(r, 25));

(async () => {
  await ctx.__ready;
  const retry = getEl('dictionaryRetry');
  check('initial failure: number error shown', getEl('numberError').textContent !== '', JSON.stringify(getEl('numberError').textContent));
  check('initial failure: retry button visible', retry.hidden === false, 'hidden=' + retry.hidden);

  // Words panel stays ungated while the dictionary is absent (#138).
  getEl('wordsInput').value = '55PIZZA';
  await getEl('wordsForm').listeners['submit'][0]({ preventDefault() {} });
  check('words panel converts without dictionary', getEl('wordsResult').innerHTML.includes('5574992'), getEl('wordsResult').innerHTML);

  (retry.listeners['click'] || []).forEach(f => f({}));
  await tick();
  check('retry refetched the dictionary', fetchCalls === 2, 'calls=' + fetchCalls);
  check('retry success hides the button', retry.hidden === true, 'hidden=' + retry.hidden);
  check('retry success clears dictionary error', getEl('numberError').textContent === '', JSON.stringify(getEl('numberError').textContent));

  getEl('numberInput').value = '9878724665';
  await getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  check('number panel converts after retry', getEl('numberResult').innerHTML.includes('9878SCHOOL'), getEl('numberResult').innerHTML);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS dictionary-retry scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_dictionary_retry_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
