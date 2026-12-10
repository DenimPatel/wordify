"""Favorites/pin for best matches (#163), Node vm harness."""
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
  const ctx = {
    document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
    window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
    navigator: { clipboard: { writeText: async () => {} } },
    console: { error: () => {}, log: console.log, warn: () => {} },
    fetch: async () => ({ ok: true, status: 200, json: async () => ['school', 'train', 'strain', 'pizza'] }),
    setTimeout, clearTimeout,
    Event: class { constructor(t) { this.type = t; } },
  };
  if (storage) ctx.localStorage = storage;
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady;', ctx);
  return { ctx, getEl };
}
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
async function submitNumber(env, value) {
  env.getEl('numberInput').value = value;
  await env.getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
}
function click(env, id, dataset) {
  (env.getEl(id).listeners['click'] || []).forEach(f => f({ target: { dataset } }));
}

(async () => {
  const storage = fakeStorage();
  let env = boot(storage);
  await env.ctx.__ready;

  await submitNumber(env, '9878724665');
  let html = env.getEl('numberResult').innerHTML;
  check('toggle rendered unpressed', html.includes('data-favorite-toggle="1"') && html.includes('aria-pressed="false"'), html.slice(0, 300));
  check('favorites block hidden before pinning', env.getEl('numberFavoritesBlock').hidden === true, 'hidden=' + env.getEl('numberFavoritesBlock').hidden);

  click(env, 'numberResult', { favoriteToggle: '1' });
  html = env.getEl('numberResult').innerHTML;
  check('after pin: pressed state', html.includes('aria-pressed="true"') && html.includes('★ Favorited'), html.slice(0, 300));
  check('after pin: favorites chip listed', env.getEl('numberFavorites').innerHTML.includes('data-favorite-run="9878724665"'), env.getEl('numberFavorites').innerHTML);
  check('after pin: announced', env.getEl('copyStatus').textContent === 'Added 9878724665 to favorites.', env.getEl('copyStatus').textContent);
  check('stored under favorites key', storage._map.get('wordify.favorites.number.v1') === '["9878724665"]', String(storage._map.get('wordify.favorites.number.v1')));

  // Favorite chip re-runs its number.
  env.getEl('numberInput').value = '';
  click(env, 'numberFavorites', { favoriteRun: '9878724665' });
  check('favorite chip fills number input', env.getEl('numberInput').value === '9878724665', env.getEl('numberInput').value);

  // Toggle off removes and unpresses.
  click(env, 'numberResult', { favoriteToggle: '1' });
  html = env.getEl('numberResult').innerHTML;
  check('toggle off: unpressed', html.includes('aria-pressed="false"'), html.slice(0, 300));
  check('toggle off: block hidden again', env.getEl('numberFavoritesBlock').hidden === true, 'hidden=' + env.getEl('numberFavoritesBlock').hidden);
  check('toggle off: announced', env.getEl('copyStatus').textContent === 'Removed 9878724665 from favorites.', env.getEl('copyStatus').textContent);

  // Re-pin, reload, remove via ×; recents clear must not touch favorites.
  click(env, 'numberResult', { favoriteToggle: '1' });
  env = boot(storage);
  await env.ctx.__ready;
  check('favorites persist across reload', env.getEl('numberFavorites').innerHTML.includes('data-favorite-run="9878724665"'), env.getEl('numberFavorites').innerHTML);
  await submitNumber(env, '9878724665');
  click(env, 'numberRecentsClear', {});
  check('recents clear leaves favorites intact', env.getEl('numberFavorites').innerHTML.includes('9878724665'), env.getEl('numberFavorites').innerHTML);
  click(env, 'numberFavorites', { favoriteRemove: '9878724665' });
  check('× removes favorite', env.getEl('numberFavoritesBlock').hidden === true && !env.getEl('numberFavorites').innerHTML.includes('9878724665'), env.getEl('numberFavorites').innerHTML);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS favorites scenarios');
})().catch((e) => { console.error('HARMESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_favorites_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
