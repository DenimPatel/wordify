"""Demo computes Number->Words once per submit (#156), Node vm harness.

Spies prove the handler derives the best match from the single
allWordifications() pass (numberToWords never called by the demo),
while canonical/no-match/single-match outputs stay identical.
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
    this.disabled = false;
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
vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady; globalThis.__W = Wordifier;', ctx);

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
async function submit(value) {
  getEl('numberInput').value = value;
  await getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  return getEl('numberResult').innerHTML;
}

(async () => {
  await ctx.__ready;
  let ntwCalls = 0;
  let allCalls = 0;
  const proto = ctx.__W.prototype;
  const origNtw = proto.numberToWords;
  const origAll = proto.allWordifications;
  proto.numberToWords = function (v) { ntwCalls++; return origNtw.call(this, v); };
  proto.allWordifications = function (v) { allCalls++; return origAll.call(this, v); };
  try {
    let html = await submit('9878724665');
    check('canonical best unchanged', html.includes('<div class="best-match">9878SCHOOL</div>'), html);
    check('demo never calls numberToWords', ntwCalls === 0, 'calls=' + ntwCalls);
    check('demo calls allWordifications exactly once', allCalls === 1, 'calls=' + allCalls);

    html = await submit('5574992');
    check('single-match best unchanged', html.includes('<div class="best-match">55PIZZA</div>'), html);
    check('still zero numberToWords calls', ntwCalls === 0, 'calls=' + ntwCalls);
    check('allWordifications once per submit', allCalls === 2, 'calls=' + allCalls);

    html = await submit('2222222');
    check('no-match state unchanged', html.includes('No wordification found'), html);
    check('no-match: still single-pass', ntwCalls === 0 && allCalls === 3, 'ntw=' + ntwCalls + ' all=' + allCalls);
  } finally {
    proto.numberToWords = origNtw;
    proto.allWordifications = origAll;
  }

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS compute-once scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_compute_once_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
