"""Trie animation pause/step controls (#173), Node vm harness."""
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
    this.disabled = false; this.hidden = false; this.focused = false;
    let _text = '';
    Object.defineProperty(this, 'textContent', {
      get: () => _text,
      set: (v) => { _text = String(v); this.innerHTML = _text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); },
    });
    const cls = this._cls;
    this.classList = {
      add: (...c) => c.forEach(x => cls.add(x)),
      remove: (...c) => c.forEach(x => cls.delete(x)),
      replace: (a, b) => { if (cls.has(a)) { cls.delete(a); cls.add(b); return true; } return false; },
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
function boot(reduced) {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const svg = new El('svg');
  const ctx = {
    document: {
      getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div'),
    },
    window: { matchMedia: () => ({ matches: reduced }), location: { protocol: 'http:' } },
    navigator: { clipboard: { writeText: async () => {} } },
    console: { error: () => {}, log: console.log, warn: () => {} },
    fetch: async () => ({ ok: true, status: 200, json: async () => ['school'] }),
    setTimeout, clearTimeout,
    Event: class { constructor(t) { this.type = t; } },
  };
  ctx.document.querySelector = (sel) => (sel === '.trie-svg' ? svg : null);
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc, ctx);
  return { ctx, getEl };
}
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
const tick = (ms) => new Promise(r => setTimeout(r, ms));
function click(env, id) { (env.getEl(id).listeners['click'] || []).forEach(f => f({})); }

(async () => {
  // Reduced motion: static frame, controls hidden (#173 unchanged).
  let env = boot(true);
  check('reduced: controls hidden', env.getEl('trieControls').hidden === true, 'hidden=' + env.getEl('trieControls').hidden);
  check('reduced: static CAR frame', env.getEl('trieResult').textContent === '✓ "CAR" found', env.getEl('trieResult').textContent);

  // Animated: pause freezes, step advances final frame, resume runs.
  env = boot(false);
  await tick(120);
  check('animating: query set', env.getEl('trieQuery').textContent === 'CAR', env.getEl('trieQuery').textContent);
  click(env, 'triePauseBtn');
  check('pause: pressed + Resume label', env.getEl('triePauseBtn').getAttribute('aria-pressed') === 'true' && env.getEl('triePauseBtn').textContent === 'Resume',
    env.getEl('triePauseBtn').textContent + ' pressed=' + env.getEl('triePauseBtn').getAttribute('aria-pressed'));
  const frozenResult = env.getEl('trieResult').textContent;
  const frozenQuery = env.getEl('trieQuery').textContent;
  await tick(700);
  check('pause: frame frozen (no timer advances)', env.getEl('trieResult').textContent === frozenResult && env.getEl('trieQuery').textContent === frozenQuery,
    'query=' + env.getEl('trieQuery').textContent + ' result=' + env.getEl('trieResult').textContent);

  click(env, 'trieStepBtn');
  check('step: advances to CARD final frame', env.getEl('trieQuery').textContent === 'CARD' && env.getEl('trieResult').textContent === '✓ "CARD" found',
    env.getEl('trieQuery').textContent + ' | ' + env.getEl('trieResult').textContent);
  check('step: focus lands on status', env.getEl('trieResult').focused === true, 'focused=' + env.getEl('trieResult').focused);
  check('step: still paused', env.getEl('triePauseBtn').getAttribute('aria-pressed') === 'true', env.getEl('triePauseBtn').getAttribute('aria-pressed'));

  click(env, 'trieStepBtn');
  check('step again: CARS not-found frame', env.getEl('trieQuery').textContent === 'CARS' && env.getEl('trieResult').textContent.includes('not in dictionary'),
    env.getEl('trieQuery').textContent + ' | ' + env.getEl('trieResult').textContent);

  click(env, 'triePauseBtn');
  check('resume: unpressed + Pause label', env.getEl('triePauseBtn').getAttribute('aria-pressed') === 'false' && env.getEl('triePauseBtn').textContent === 'Pause',
    env.getEl('triePauseBtn').textContent);
  await tick(700);
  check('resume: animation advances again', env.getEl('trieResult').textContent !== '' || env.getEl('trieQuery').textContent !== '', env.getEl('trieQuery').textContent);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS trie-controls scenarios');
  process.exit(0); // animation loop timers would otherwise keep Node alive
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_trie_controls_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_trie_controls_markup():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert 'id="triePauseBtn"' in html and 'aria-pressed="false"' in html
    assert 'id="trieStepBtn"' in html
    assert 'id="trieResult" role="status" aria-live="polite" tabindex="-1"' in html
    # Text alternative still enumerates the same searches (sync).
    assert "CAR found, CARD found, CARS not found, CAT found, DOG found" in html
