"""Paginated All-results rendering (#200), Node vm harness."""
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
    this.disabled = false; this.focused = false;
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
function bigWords() {
  const letters = ['a', 'b', 'c'];
  const words = [];
  for (const a of letters) for (const b of letters) words.push(a + b);
  for (const a of letters) for (const b of letters) for (const c of letters) words.push(a + b + c);
  return words;
}
const byId = new Map();
const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
const ctx = {
  document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
  window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
  navigator: { clipboard: { writeText: async () => {} } },
  console: { error: () => {}, log: console.log, warn: () => {} },
  fetch: async () => ({ ok: true, status: 200, json: async () => bigWords() }),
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
function chipCount(html) { return (html.match(/<span class="chip">/g) || []).length; }
function allTotal(html) { const m = html.match(/All wordifications \((\d+)\)/); return m ? Number(m[1]) : null; }
function showMore(html) { const m = html.match(/Show more \((\d+) more\)/); return m ? Number(m[1]) : null; }

(async () => {
  await ctx.__ready;
  getEl('numberInput').value = '2222222';
  await getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  let html = getEl('numberResult').innerHTML;
  const total = allTotal(html);
  check('many matches: All total reported', total !== null && total > 40, 'total=' + total + ' html=' + String(html).slice(0, 300));
  check('initial paint capped at 20 chips', chipCount(html) === 20, 'chips=' + chipCount(html));
  check('show-more reports exact remainder', showMore(html) === total - 20, 'remaining=' + showMore(html) + ' total=' + total);
  check('summary reports full total once', html.includes(total + ' wordifications found.') || html.includes((total + 1) + ' wordifications found.'), String(html).slice(0, 200));
  const bestM = html.match(/<div class="best-match">([^<]+)<\/div>/);
  check('best match present', !!bestM, html.slice(0, 300));
  if (bestM) {
    const visible = html.split('>' + bestM[1] + '<').length - 1;
    check('best rendered as content exactly once (#80)', visible === 1, 'visible=' + visible + ' best=' + bestM[1]);
  }

  (getEl('numberResult').listeners['click'] || []).forEach(f => f({ target: { dataset: { showMore: '1' } } }));
  html = getEl('numberResult').innerHTML;
  check('after show-more: 40 chips', chipCount(html) === 40, 'chips=' + chipCount(html));
  check('after show-more: remainder decreased by 20', showMore(html) === total - 40, 'remaining=' + showMore(html));

  // Drain remaining pages.
  let guard = 0;
  while (showMore(getEl('numberResult').innerHTML) !== null && guard++ < 50) {
    (getEl('numberResult').listeners['click'] || []).forEach(f => f({ target: { dataset: { showMore: '1' } } }));
  }
  html = getEl('numberResult').innerHTML;
  check('drained: all chips rendered', chipCount(html) === total, 'chips=' + chipCount(html) + ' total=' + total);
  check('drained: no show-more button', showMore(html) === null, 'remaining=' + showMore(html));

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS pagination scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_pagination_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
