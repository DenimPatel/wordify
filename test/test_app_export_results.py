"""Copy-all / download / share of the full Number result set (#172)."""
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
    this.disabled = false; this.clicked = false;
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
  click() { this.clicked = true; }
  querySelectorAll() { return []; }
  querySelector() { return null; }
  closest() { return null; }
  dispatchEvent() { return true; }
  requestSubmit() {}
}
const byId = new Map();
const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
let copiedText = null;
let sharedPayload = null;
let blobParts = null;
let blobType = null;
let objectUrl = null;
let revokedUrl = null;
let lastAnchor = null;
class FakeBlob { constructor(parts, opts) { blobParts = parts; blobType = opts && opts.type; } }
const ctx = {
  document: {
    getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null,
    createElement: () => { lastAnchor = new El('a'); return lastAnchor; },
  },
  window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
  navigator: {
    clipboard: { writeText: async (t) => { copiedText = t; } },
    share: async (payload) => { sharedPayload = payload; },
  },
  Blob: FakeBlob,
  URL: {
    createObjectURL: (b) => { objectUrl = 'blob:fake'; return objectUrl; },
    revokeObjectURL: (u) => { revokedUrl = u; },
  },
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
const tick = () => new Promise(r => setTimeout(r, 10));
function clickExport(kind) {
  (getEl('numberResult').listeners['click'] || []).forEach(f => f({ target: { dataset: { export: kind } } }));
}
const EXPECTED = '9878724665\n9878SCHOOL\n98STRAIN65\n987TRAIN65';

(async () => {
  await ctx.__ready;
  getEl('numberInput').value = '9878724665';
  await getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  const html = getEl('numberResult').innerHTML;
  check('export row rendered', html.includes('data-export="copy-all"') && html.includes('data-export="download"') && html.includes('data-export="share"'), html);

  clickExport('copy-all');
  await tick();
  check('copy-all payload: query header + best + others', copiedText === EXPECTED, JSON.stringify(copiedText));
  check('copy-all announced concisely', getEl('copyStatus').textContent === 'Copied all 3 result(s) for 9878724665.', getEl('copyStatus').textContent);

  clickExport('download');
  await tick();
  check('download blob text is export text', blobParts && blobParts[0] === EXPECTED, JSON.stringify(blobParts));
  check('download blob is plain text', blobType && blobType.startsWith('text/plain'), String(blobType));
  check('download anchor clicked with filename', lastAnchor && lastAnchor.clicked === true && lastAnchor.download === 'wordify-9878724665.txt', JSON.stringify(lastAnchor && {clicked: lastAnchor.clicked, download: lastAnchor.download}));
  check('object URL revoked after click', revokedUrl === 'blob:fake', String(revokedUrl));
  check('download announced', getEl('copyStatus').textContent === 'Downloaded wordify-9878724665.txt.', getEl('copyStatus').textContent);

  clickExport('share');
  await tick();
  check('native share used with export text', sharedPayload && sharedPayload.text === EXPECTED, JSON.stringify(sharedPayload));
  check('share announced', getEl('copyStatus').textContent === 'Shared results.', getEl('copyStatus').textContent);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS export-results scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_export_results_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
