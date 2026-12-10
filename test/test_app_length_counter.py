"""Cleaned-length counter + 0/1 position hint (#158), Node vm harness."""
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
const ctx = {
  document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
  window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
  console: { error: () => {}, log: console.log, warn: () => {} },
  fetch: async () => ({ ok: true, status: 200, json: async () => ['school'] }),
  setTimeout, clearTimeout,
  Event: class { constructor(t) { this.type = t; } },
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(trieSrc, ctx);
vm.runInContext(wordifierSrc, ctx);
vm.runInContext(appSrc, ctx);

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function type(value) {
  getEl('numberInput').value = value;
  (getEl('numberInput').listeners['input'] || []).forEach(f => f({}));
}
const counter = getEl('numberCounter');
const hint = getEl('numberPositionHint');

check('initial counter 0/13', counter.textContent === '0 / 13 characters', counter.textContent);
type('555-0100');
check('formatted cleaned length 7/13', counter.textContent === '7 / 13 characters', counter.textContent);
check('first 0 pinpointed at cleaned position 4',
  hint.textContent === "'0' at cleaned position 4 is not allowed after the first two digits.", hint.textContent);
type('(987) 872-4665');
check('punctuation ignored: 10/13', counter.textContent === '10 / 13 characters', counter.textContent);
check('valid number: no position hint', hint.textContent === '', JSON.stringify(hint.textContent));
type('98787246651234');
check('over-long counted 14/13', counter.textContent === '14 / 13 characters', counter.textContent);
check('over-long counter flagged', counter.classList.contains('over'), [...counter._cls].join(','));
// Clear resets the counter through the #168 wiring.
type('5550100');
(getEl('numberClear').listeners['click'] || []).forEach(f => f({}));
check('clear empties input', getEl('numberInput').value === '', JSON.stringify(getEl('numberInput').value));
check('clear resets counter', counter.textContent === '0 / 13 characters', counter.textContent);
check('clear clears position hint', hint.textContent === '', JSON.stringify(hint.textContent));

if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
console.log('PASS length-counter scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_length_counter_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
