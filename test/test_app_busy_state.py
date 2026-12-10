"""Busy state during Number->Words compute (#155), Node vm harness."""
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

function boot(fetchImpl) {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const ctx = {
    document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
    window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
    navigator: { clipboard: { writeText: async () => {} } },
    console: { error: () => {}, log: console.log, warn: () => {} },
    fetch: fetchImpl,
    setTimeout, clearTimeout,
    Event: class { constructor(t) { this.type = t; } },
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady;', ctx);
  return { ctx, getEl };
}

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
const tick = (ms) => new Promise(r => setTimeout(r, ms));
function busyState(getEl) {
  const btn = getEl('numberSubmit');
  return { disabled: btn.disabled, text: btn.textContent, ariaBusy: getEl('numberResult').getAttribute('aria-busy') };
}
function checkCleared(name, getEl) {
  const b = busyState(getEl);
  check(name + ': button re-enabled', b.disabled === false, JSON.stringify(b));
  check(name + ': button label restored', b.text === 'Wordify', JSON.stringify(b));
  check(name + ': aria-busy cleared', b.ariaBusy === null, JSON.stringify(b));
}

(async () => {
  // Slow dictionary: busy must be visible mid-flight, cleared after.
  const slowFetch = () => new Promise(res => setTimeout(() =>
    res({ ok: true, status: 200, json: async () => ['school', 'train', 'strain'] }), 60));
  let env = boot(slowFetch);
  env.getEl('numberInput').value = '9878724665';
  // Submit while the slow fetch is still pending (do not await ready):
  // the handler must show busy while it waits.
  const handler = env.getEl('numberForm').listeners['submit'][0];
  const pending = handler({ preventDefault() {} });
  await tick(10);
  let b = busyState(env.getEl);
  check('mid-flight: submit disabled', b.disabled === true, JSON.stringify(b));
  check('mid-flight: loading label shown', b.text.includes('Loading'), b.text);
  check('mid-flight: aria-busy set', b.ariaBusy === 'true', JSON.stringify(b));
  await pending;
  checkCleared('success', env.getEl);
  check('success renders best match', env.getEl('numberResult').innerHTML.includes('9878SCHOOL'), env.getEl('numberResult').innerHTML);

  // Empty submit path also clears.
  env.getEl('numberInput').value = '';
  await handler({ preventDefault() {} });
  checkCleared('empty submit', env.getEl);

  // No-match path also clears.
  env.getEl('numberInput').value = '2222222';
  await handler({ preventDefault() {} });
  checkCleared('no-match', env.getEl);
  check('no-match message shown', env.getEl('numberResult').innerHTML.includes('No wordification found'), env.getEl('numberResult').innerHTML);

  // Dictionary failure path also clears.
  const failFetch = async () => ({ ok: false, status: 500, json: async () => [] });
  env = boot(failFetch);
  await env.ctx.__ready;
  env.getEl('numberInput').value = '9878724665';
  await env.getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  checkCleared('dictionary failure', env.getEl);
  check('dictionary failure error shown', env.getEl('numberError').textContent !== '', JSON.stringify(env.getEl('numberError').textContent));

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS busy-state scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_busy_state_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
