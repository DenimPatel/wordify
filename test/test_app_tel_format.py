"""Tap-to-call + grouped dialable display for Words->Number (#166)."""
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
  fetch: async () => ({ ok: true, status: 200, json: async () => ['school', 'pizza'] }),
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
async function submitWords(value) {
  getEl('wordsInput').value = value;
  await getEl('wordsForm').listeners['submit'][0]({ preventDefault() {} });
  return getEl('wordsResult').innerHTML;
}

(async () => {
  await ctx.__ready;
  let html = await submitWords('9878SCHOOL');
  check('10-digit: grouped display', html.includes('>(987) 872-4665</a>'), html);
  check('10-digit: tel href digits only', html.includes('href="tel:9878724665"'), html);
  check('10-digit: accessible call label', html.includes('aria-label="Call (987) 872-4665"'), html);
  check('copy payload stays raw digits', html.includes('data-copy="9878724665"'), html);

  html = await submitWords('55PIZZA');
  check('7-digit: tel href', html.includes('href="tel:5574992"'), html);
  check('7-digit: ungrouped display', html.includes('>5574992</a>'), html);

  html = await submitWords('1-800-FLOWERS');
  check('formatted input: href stripped to digits', html.includes('href="tel:18003569377"'), html);
  check('formatted input: +1 grouped display', html.includes('>+1 (800) 356-9377</a>'), html);
  check('copy payload digits only', html.includes('data-copy="18003569377"'), html);

  // Number panel vanity best match must never become a tel: link.
  getEl('numberInput').value = '9878724665';
  await getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  const nhtml = getEl('numberResult').innerHTML;
  check('vanity best match stays text (no tel:)', nhtml.includes('<div class="best-match">9878SCHOOL</div>') && !nhtml.includes('tel:'), nhtml);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS tel-format scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_tel_format_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
