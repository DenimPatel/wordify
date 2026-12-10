"""Kept-prefix vs wordified-suffix preview (#160), Node vm harness."""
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
const preview = getEl('numberPreview');

check('empty input: empty preview', preview.innerHTML === '', JSON.stringify(preview.innerHTML));
type('(987) 872-4665');
check('formatted paste: kept 98', preview.innerHTML.includes('<span class="preview-kept">98</span>'), preview.innerHTML);
check('formatted paste: wordified remainder', preview.innerHTML.includes('<span class="preview-wordified">78724665</span>'), preview.innerHTML);
check('labels present', preview.innerHTML.includes('>kept<') && preview.innerHTML.includes('>wordified<'), preview.innerHTML);
type('9');
check('single char: only kept part', preview.innerHTML.includes('<span class="preview-kept">9</span>') && !preview.innerHTML.includes('preview-wordified'), preview.innerHTML);
type('98');
check('two chars: still only kept part', !preview.innerHTML.includes('preview-wordified'), preview.innerHTML);
type('');
check('cleared value: empty preview', preview.innerHTML === '', JSON.stringify(preview.innerHTML));
type('<b>98</b>76');
check('html-looking paste escaped/no live tag', !preview.innerHTML.includes('<b>'), preview.innerHTML);

if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
console.log('PASS prefix-preview scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_prefix_preview_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
