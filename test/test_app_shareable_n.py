"""Shareable ?n= demo links + best-match copy (#129), Node vm harness."""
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
function boot(search, clipboardMode) {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const state = { copiedText: null, replaceCalls: [] };
  const ctx = {
    document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
    window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:', search, pathname: '/index.html', hash: '#demo' } },
    location: { protocol: 'http:', search, pathname: '/index.html', hash: '#demo' },
    history: { replaceState: (s, t, u) => { state.replaceCalls.push(u); } },
    URLSearchParams,
    navigator: { clipboard: { writeText: async (t) => {
      if (clipboardMode === 'reject') throw new Error('denied');
      state.copiedText = t;
    } } },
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
  return { ctx, getEl, state };
}
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
const tick = () => new Promise(r => setTimeout(r, 30));
async function submitNumber(env, value) {
  env.getEl('numberInput').value = value;
  await env.getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
}

(async () => {
  // ?n= auto-run on load, hash preserved.
  let env = boot('?n=5574992', 'ok');
  await env.ctx.__ready;
  await tick();
  check('?n= sets input value', env.getEl('numberInput').value === '5574992', env.getEl('numberInput').value);
  check('?n= auto-runs conversion', env.getEl('numberResult').innerHTML.includes('55PIZZA'), env.getEl('numberResult').innerHTML.slice(0, 200));
  check('autorun writes canonical mode/q preserving hash (#157)', env.state.replaceCalls.includes('/index.html?mode=number&q=5574992#demo'), JSON.stringify(env.state.replaceCalls));

  // Best-match copy resolves.
  await submitNumber(env, '9878724665');
  check('submit updates q param', env.state.replaceCalls.includes('/index.html?mode=number&q=9878724665#demo'), JSON.stringify(env.state.replaceCalls));
  check('best copy button rendered', env.getEl('numberResult').innerHTML.includes('data-copy="9878SCHOOL"'), env.getEl('numberResult').innerHTML.slice(0, 300));
  (env.getEl('numberResult').listeners['click'] || []).forEach(f => f({ target: { dataset: { copy: '9878SCHOOL' } } }));
  await tick();
  check('best copy clipboard payload', env.state.copiedText === '9878SCHOOL', String(env.state.copiedText));

  // Validation error removes the param (pinned decision).
  await submitNumber(env, '5550100');
  check('validation error removes q param', env.state.replaceCalls[env.state.replaceCalls.length - 1] === '/index.html?mode=number#demo', JSON.stringify(env.state.replaceCalls));

  // No param: no autorun; submit writes param (punctuation round-trips).
  env = boot('', 'ok');
  await env.ctx.__ready;
  await tick();
  check('no param: no autorun result', env.getEl('numberResult').innerHTML === '', JSON.stringify(env.getEl('numberResult').innerHTML));
  await submitNumber(env, '(987) 872-4665');
  check('formatted submit wordifies', env.getEl('numberResult').innerHTML.includes('9878SCHOOL'), env.getEl('numberResult').innerHTML.slice(0, 200));
  check('formatted submit URL-encodes param', env.state.replaceCalls.some(u => u.includes('%28987%29+872-4665')), JSON.stringify(env.state.replaceCalls));

  // Markup payload stays data-only.
  env = boot('?n=%3Cscript%3Ealert(1)%3C%2Fscript%3E', 'ok');
  await env.ctx.__ready;
  await tick();
  check('markup param lands in input value only', env.getEl('numberInput').value === '<script>alert(1)</script>', env.getEl('numberInput').value);
  check('markup param never becomes live HTML', !env.getEl('numberResult').innerHTML.includes('<script>'), env.getEl('numberResult').innerHTML.slice(0, 200));

  // Clipboard rejection: failure feedback, no uncaught error.
  env = boot('?n=9878724665', 'reject');
  await env.ctx.__ready;
  await tick();
  (env.getEl('numberResult').listeners['click'] || []).forEach(f => f({ target: { dataset: { copy: '9878SCHOOL' } } }));
  await tick();
  check('clipboard rejection shows failure feedback', env.getEl('copyStatus').textContent.startsWith('Copy failed'), env.getEl('copyStatus').textContent);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS shareable-n scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_shareable_n_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
