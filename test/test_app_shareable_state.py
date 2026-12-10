"""Shareable mode/q/w URL state + Copy link (#157), Node vm harness."""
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
function boot(search) {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const state = { copiedText: null, replaceCalls: [] };
  const loc = { protocol: 'http:', search, pathname: '/index.html', hash: '#demo', origin: 'http://localhost', href: 'http://localhost/index.html' + search };
  const ctx = {
    document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
    window: { matchMedia: () => ({ matches: true }), location: loc },
    location: loc,
    history: { replaceState: (s, t, u) => { state.replaceCalls.push(u); } },
    URLSearchParams,
    navigator: { clipboard: { writeText: async (t) => { state.copiedText = t; } } },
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
async function submit(env, formId, inputId, value) {
  env.getEl(inputId).value = value;
  await env.getEl(formId).listeners['submit'][0]({ preventDefault() {} });
}
function shareState(env) {
  return vm.runInContext('({mode: shareState.mode, q: shareState.q, w: shareState.w})', env.ctx);
}

(async () => {
  // Words mode restore + autorun.
  let env = boot('?mode=words&w=55PIZZA');
  await env.ctx.__ready;
  await tick();
  check('words mode: input restored', env.getEl('wordsInput').value === '55PIZZA', env.getEl('wordsInput').value);
  check('words mode: autorun converts', env.getEl('wordsResult').innerHTML.includes('5574992'), env.getEl('wordsResult').innerHTML);
  let ss = shareState(env);
  check('words mode: state', ss.mode === 'words' && ss.w === '55PIZZA', JSON.stringify(ss));
  check('words mode: URL rewritten with mode+w', env.state.replaceCalls.some(u => u.includes('mode=words') && u.includes('w=55PIZZA') && u.endsWith('#demo')), JSON.stringify(env.state.replaceCalls));

  // Number mode restore.
  env = boot('?mode=number&q=9878724665');
  await env.ctx.__ready;
  await tick();
  check('number mode: autorun best', env.getEl('numberResult').innerHTML.includes('9878SCHOOL'), env.getEl('numberResult').innerHTML.slice(0, 200));
  ss = shareState(env);
  check('number mode: state', ss.mode === 'number' && ss.q === '9878724665', JSON.stringify(ss));

  // Invalid mode falls back to number defaults safely.
  env = boot('?mode=banana&q=5574992');
  await env.ctx.__ready;
  await tick();
  ss = shareState(env);
  check('invalid mode: falls back to number', ss.mode === 'number' && env.getEl('numberResult').innerHTML.includes('55PIZZA'), JSON.stringify(ss) + env.getEl('numberResult').innerHTML.slice(0, 120));

  // Tab activation syncs mode into URL.
  const fakeTab = { dataset: { target: 'panel-words' }, classList: { toggle() {} }, setAttribute() {} };
  vm.runInContext('activateDemoTab', env.ctx)(fakeTab);
  ss = shareState(env);
  check('tab switch syncs mode', ss.mode === 'words' && env.state.replaceCalls[env.state.replaceCalls.length - 1].includes('mode=words'), JSON.stringify(ss) + JSON.stringify(env.state.replaceCalls));

  // Copy link after a conversion copies the canonical absolute URL.
  env = boot('');
  await env.ctx.__ready;
  await submit(env, 'numberForm', 'numberInput', '9878724665');
  (env.getEl('copyLinkBtn').listeners['click'] || []).forEach(f => f({}));
  await tick();
  check('copy link payload', env.state.copiedText === 'http://localhost/index.html?mode=number&q=9878724665#demo', String(env.state.copiedText));
  check('copy link announced', env.getEl('copyStatus').textContent === 'Link copied — share it anywhere.', env.getEl('copyStatus').textContent);

  // Markup in w stays data-only.
  env = boot('?mode=words&w=%3Cscript%3E');
  await env.ctx.__ready;
  await tick();
  check('markup w: value-only, no live HTML', env.getEl('wordsInput').value === '<script>' && !env.getEl('wordsResult').innerHTML.includes('<script>'), env.getEl('wordsInput').value + ' | ' + env.getEl('wordsResult').innerHTML.slice(0, 120));

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS shareable-state scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_shareable_state_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
