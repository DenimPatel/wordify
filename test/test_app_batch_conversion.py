"""Demo batch conversion: paste lines, per-line results (#191)."""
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
    this.disabled = false; this.hidden = true;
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
  removeAttribute(k) { if (this.attrs) delete this.attrs[k]; }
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
  navigator: { clipboard: { writeText: async () => {} } },
  console: { error: () => {}, log: console.log, warn: () => {} },
  fetch: async () => ({ ok: true, status: 200, json: async () => ['school', 'train', 'strain', 'pizza'] }),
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
const tick = () => new Promise(r => setTimeout(r, 30));
async function runBatch(text) {
  getEl('batchInput').value = text;
  (getEl('batchRun').listeners['click'] || []).forEach(f => f({}));
  await tick();
  return getEl('batchResult').innerHTML;
}

(async () => {
  await ctx.__ready;
  let html = await runBatch('9878724665\n5550100\n2222222\n\n5574992');
  check('valid line wordifies', html.includes('9878SCHOOL'), html);
  check('pizza line wordifies', html.includes('55PIZZA'), html);
  check('invalid line named error', html.includes('Digits after the first two cannot contain 0 or 1.'), html);
  check('no-match line stated', html.includes('No wordification found'), html);
  check('blank lines ignored, count exact', html.includes('4 number(s) checked.'), html);
  check('results are list items', html.includes('<ol class="batch-list">') && html.includes('<li>'), html);
  check('busy cleared after batch', getEl('numberSubmit').disabled === false, 'disabled=' + getEl('numberSubmit').disabled);

  const many = Array.from({ length: 55 }, () => '9878724665').join('\n');
  html = await runBatch(many);
  check('cap notice with totals', html.includes('Showing first 50 of 55 lines'), html.slice(-300));
  check('cap renders exactly 50 items', (html.match(/<li>/g) || []).length === 50, 'items=' + (html.match(/<li>/g) || []).length);

  html = await runBatch('   \n\n');
  check('empty paste: no items', html === '', JSON.stringify(html));
  check('empty paste announced', getEl('copyStatus').textContent === 'Paste at least one number, one per line.', getEl('copyStatus').textContent);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS batch-conversion scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_batch_conversion_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
