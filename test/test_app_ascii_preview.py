"""One-click ASCII preview for non-ASCII word entries (#175)."""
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
  fetch: async () => ({ ok: true, status: 200, json: async () => ['school'] }),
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
  let html = await submitWords('café');
  check('accented entry: library error names the character',
    getEl('wordsError').textContent.includes('é'), getEl('wordsError').textContent);
  check('preview chip offered with conversion',
    html.includes('data-ascii-value="cafe"') && html.includes('Try cafe → 2233'), html);
  check('original accented input left intact', getEl('wordsInput').value === 'café', getEl('wordsInput').value);

  (getEl('wordsResult').listeners['click'] || []).forEach(f => f({ target: { dataset: { asciiValue: 'cafe' } } }));
  check('chip click fills stripped spelling', getEl('wordsInput').value === 'cafe', getEl('wordsInput').value);

  html = await submitWords('naïve');
  check('naïve preview', html.includes('data-ascii-value="naive"') && html.includes('→ 62483'), html);

  html = await submitWords('smør');
  check('non-decomposable letter: error, no chip', html === '' && getEl('wordsError').textContent.includes('ø'), html + ' | ' + getEl('wordsError').textContent);

  // Library behaviour itself is unchanged (raw café still rejects):
  // covered by the shared parity fixtures; assert here directly too.
  let threw = false;
  try { ctx.Wordifier ? null : null; } catch (_) {}
  try { vm.runInContext("Wordifier.wordsToNumber('café')", ctx); } catch (e) { threw = /Unsupported character/.test(String(e && e.message || e)); }
  check('library still rejects café', threw === true, 'threw=' + threw);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS ascii-preview scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_ascii_preview_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
