"""One-click transfer of a result into the other panel (#161)."""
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
  focus() { this.focused = true; }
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
  await getEl(formId).listeners['submit'][0]({ preventDefault() {} });
}
function clickResult(resultId, dataset) {
  (getEl(resultId).listeners['click'] || []).forEach(f => f({ target: { dataset } }));
}

(async () => {
  await ctx.__ready;
  await submit('numberForm', 'numberInput', '9878724665');
  const nhtml = getEl('numberResult').innerHTML;
  check('best match offers Convert-this transfer to words panel',
    nhtml.includes('data-transfer-target="panel-words"') && nhtml.includes('data-value="9878SCHOOL"'), nhtml);
  check('best match text contract unchanged',
    nhtml.includes('<div class="best-match">9878SCHOOL</div>'), nhtml);

  clickResult('numberResult', { transferTarget: 'panel-words', value: '9878SCHOOL' });
  check('words input filled by transfer', getEl('wordsInput').value === '9878SCHOOL', getEl('wordsInput').value);
  check('focus lands in destination input', getEl('wordsInput').focused === true, 'not focused');
  // Harness requestSubmit is a stub; fire the destination submit as a
  // real form would, proving the round trip converts back.
  await getEl('wordsForm').listeners['submit'][0]({ preventDefault() {} });
  check('round trip converts back to digits', getEl('wordsResult').innerHTML.includes('9878724665'), getEl('wordsResult').innerHTML);

  const whtml = getEl('wordsResult').innerHTML;
  check('words result offers Wordify-this transfer to number panel',
    whtml.includes('data-transfer-target="panel-number"') && whtml.includes('data-value="9878724665"'), whtml);
  clickResult('wordsResult', { transferTarget: 'panel-number', value: '9878724665' });
  check('number input filled by transfer', getEl('numberInput').value === '9878724665', getEl('numberInput').value);
  check('focus lands in number input', getEl('numberInput').focused === true, 'not focused');

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS panel-transfer scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_panel_transfer_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
