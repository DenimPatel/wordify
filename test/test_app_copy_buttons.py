"""One-tap copy buttons for demo results (#153), Node vm harness.

Best-match copy itself is #129; this covers All-match chips and the
Words->Number result. Harness also re-checks the #80 polish contract
(best once, count == chips) still holds with buttons present.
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
let copiedText = null;
const ctx = {
  document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('textarea') },
  window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
  navigator: { clipboard: { writeText: async (t) => { copiedText = t; } } },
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
async function submit(formId, inputId, value) {
  getEl(inputId).value = value;
  const h = getEl(formId).listeners['submit'][0];
  check(formId + ' handler', typeof h === 'function', 'missing');
  if (h) await h({ preventDefault() {} });
}
const tick = () => new Promise(r => setTimeout(r, 10));

(async () => {
  await ctx.__ready;
  await submit('numberForm', 'numberInput', '9878724665');
  const html = getEl('numberResult').innerHTML;
  const chipCount = (html.match(/<span class="chip">/g) || []).length;
  const copyBtns = [...html.matchAll(/<button type="button" class="copy-btn" data-copy="([^"]+)"/g)].map(m => m[1]);
  check('chip count still 2 (#80)', chipCount === 2, 'chips=' + chipCount + ' html=' + html);
  check('every chip has a copy button (plus best = chips+1)', copyBtns.length === chipCount + 1, JSON.stringify(copyBtns));
  check('copy values are best + non-best matches', JSON.stringify([...copyBtns].sort()) === JSON.stringify(['9878SCHOOL', '987TRAIN65', '98STRAIN65']), JSON.stringify(copyBtns));
  check('best match copy button present exactly once (#129 landed)', copyBtns.filter(x => x === '9878SCHOOL').length === 1, JSON.stringify(copyBtns));

  (getEl('numberResult').listeners['click'] || []).forEach(f => f({ target: { dataset: { copy: '987TRAIN65' } } }));
  await tick();
  check('clipboard received raw chip text', copiedText === '987TRAIN65', String(copiedText));
  check('copied announced via live status', getEl('copyStatus').textContent === 'Copied 987TRAIN65', getEl('copyStatus').textContent);

  await submit('wordsForm', 'wordsInput', '55PIZZA');
  const whtml = getEl('wordsResult').innerHTML;
  check('words result has copy button with digits', whtml.includes('data-copy="5574992"'), whtml);
  (getEl('wordsResult').listeners['click'] || []).forEach(f => f({ target: { dataset: { copy: '5574992' } } }));
  await tick();
  check('words clipboard received digits', copiedText === '5574992', String(copiedText));

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS copy-buttons scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_copy_buttons_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
