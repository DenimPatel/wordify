"""Standard/Large text-size preference (#195), Node vm harness."""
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
function fakeStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => { map.set(k, String(v)); },
    removeItem: (k) => { map.delete(k); },
    _map: map,
  };
}
function boot(storage) {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const documentElement = new El('html');
  const ctx = {
    document: { getElementById: getEl, documentElement, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
    window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
    navigator: { clipboard: { writeText: async () => {} } },
    console: { error: () => {}, log: console.log, warn: () => {} },
    fetch: async () => ({ ok: true, status: 200, json: async () => ['school'] }),
    setTimeout, clearTimeout,
    Event: class { constructor(t) { this.type = t; } },
  };
  if (storage) ctx.localStorage = storage;
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc, ctx);
  return { ctx, getEl, documentElement };
}
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function click(env) { (env.getEl('textSizeToggle').listeners['click'] || []).forEach(f => f({})); }

const storage = fakeStorage();
let env = boot(storage);
check('default: standard', env.documentElement.dataset.textSize === 'standard', JSON.stringify(env.documentElement.dataset));
check('default: toggle unpressed / Large label',
  env.getEl('textSizeToggle').getAttribute('aria-pressed') === 'false' && env.getEl('textSizeToggle').textContent === 'Large text',
  env.getEl('textSizeToggle').textContent);

click(env);
check('toggle: large applied', env.documentElement.dataset.textSize === 'large', JSON.stringify(env.documentElement.dataset));
check('toggle: pressed + Standard label',
  env.getEl('textSizeToggle').getAttribute('aria-pressed') === 'true' && env.getEl('textSizeToggle').textContent === 'Standard text',
  env.getEl('textSizeToggle').textContent);
check('toggle: persisted', storage._map.get('wordify.textSize.v1') === 'large', String(storage._map.get('wordify.textSize.v1')));

// Reload with same storage restores large at load.
env = boot(storage);
check('reload: large restored at load', env.documentElement.dataset.textSize === 'large', JSON.stringify(env.documentElement.dataset));

click(env);
check('toggle back: standard + persisted', env.documentElement.dataset.textSize === 'standard' && storage._map.get('wordify.textSize.v1') === 'standard',
  JSON.stringify(env.documentElement.dataset) + ' stored=' + storage._map.get('wordify.textSize.v1'));

// No localStorage at all: toggle still works for the visit.
env = boot(null);
click(env);
check('no storage: toggle still applies', env.documentElement.dataset.textSize === 'large', JSON.stringify(env.documentElement.dataset));

if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
console.log('PASS text-size scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_text_size_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_large_text_css_rules_present():
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    assert 'html[data-text-size="large"] .demo-input' in css
    assert 'html[data-text-size="large"] .best-match' in css
