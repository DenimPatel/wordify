"""Focus + announce completed results (#169), Node vm harness."""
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
    this.focused = false;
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
async function submit(formId, inputId, value) {
  getEl(inputId).value = value;
  await getEl(formId).listeners['submit'][0]({ preventDefault() {} });
}

(async () => {
  await ctx.__ready;
  const numRes = getEl('numberResult');
  const wordsRes = getEl('wordsResult');

  await submit('numberForm', 'numberInput', '9878724665');
  check('number success: focus on result region', numRes.focused === true, 'focused=' + numRes.focused);
  check('summary announces count once', (numRes.innerHTML.match(/3 wordifications found\./g) || []).length === 1, numRes.innerHTML);
  check('best still rendered once', numRes.innerHTML.includes('<div class="best-match">9878SCHOOL</div>'), numRes.innerHTML);

  numRes.focused = false;
  await submit('numberForm', 'numberInput', '5574992');
  check('single match: focus moves', numRes.focused === true, 'focused=' + numRes.focused);
  check('single match: singular summary', numRes.innerHTML.includes('1 wordification found.'), numRes.innerHTML);

  numRes.focused = false;
  await submit('numberForm', 'numberInput', '2222222');
  check('no-match: focus moves to empty state', numRes.focused === true, 'focused=' + numRes.focused);
  check('no-match: summary present', numRes.innerHTML.includes('No wordifications found.'), numRes.innerHTML);

  wordsRes.focused = false;
  await submit('wordsForm', 'wordsInput', '55PIZZA');
  check('words success: focus on result region', wordsRes.focused === true, 'focused=' + wordsRes.focused);
  check('words summary announces digits', wordsRes.innerHTML.includes('Converted to 5574992.'), wordsRes.innerHTML);

  // Error path: focus stays put; aria-invalid wiring untouched.
  numRes.focused = false;
  await submit('numberForm', 'numberInput', '5550100');
  check('error path: focus NOT moved to result', numRes.focused === false, 'focused=' + numRes.focused);
  check('error path: aria-invalid still set', getEl('numberInput').getAttribute('aria-invalid') === 'true', JSON.stringify(getEl('numberInput').attrs));

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS focus-announce scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_focus_announce_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_result_regions_focusable_in_html():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert 'id="numberResult" role="status" aria-live="polite" tabindex="-1"' in html
    assert 'id="wordsResult" role="status" aria-live="polite" tabindex="-1"' in html
