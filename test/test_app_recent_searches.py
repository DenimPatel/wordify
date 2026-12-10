"""Recent searches on-device (#162), Node vm harness."""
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
async function submit(env, formId, inputId, value) {
  env.getEl(inputId).value = value;
  await env.getEl(formId).listeners['submit'][0]({ preventDefault() {} });
}
function click(env, id, dataset) {
  (env.getEl(id).listeners['click'] || []).forEach(f => f({ target: { dataset } }));
}
function occurrences(html, needle) { return html.split(needle).length - 1; }

(async () => {
  const storage = fakeStorage();
  let env = boot(storage);
  await env.ctx.__ready;
  check('initial: recents block hidden', env.getEl('numberRecentsBlock').hidden === true, 'hidden=' + env.getEl('numberRecentsBlock').hidden);

  await submit(env, 'numberForm', 'numberInput', '9878724665');
  let html = env.getEl('numberRecents').innerHTML;
  check('canonical recorded as chip', html.includes('data-recent-run="9878724665"'), html);
  check('block visible after record', env.getEl('numberRecentsBlock').hidden === false, 'hidden=' + env.getEl('numberRecentsBlock').hidden);

  await submit(env, 'numberForm', 'numberInput', '5574992');
  html = env.getEl('numberRecents').innerHTML;
  check('newest first', html.indexOf('5574992') !== -1 && html.indexOf('5574992') < html.indexOf('9878724665'), html);

  await submit(env, 'numberForm', 'numberInput', '9878724665');
  html = env.getEl('numberRecents').innerHTML;
  check('resubmit dedupes to one chip', occurrences(html, 'data-recent-run="9878724665"') === 1, html);

  await submit(env, 'wordsForm', 'wordsInput', '55PIZZA');
  check('words recent recorded separately', env.getEl('wordsRecents').innerHTML.includes('data-recent-run="55PIZZA"'), env.getEl('wordsRecents').innerHTML);
  check('words panel does not pollute number recents', !env.getEl('numberRecents').innerHTML.includes('55PIZZA'), env.getEl('numberRecents').innerHTML);

  // Reload: fresh boot, same storage -> chips restored at load.
  env = boot(storage);
  await env.ctx.__ready;
  check('recents persist across reload', env.getEl('numberRecents').innerHTML.includes('data-recent-run="9878724665"'), env.getEl('numberRecents').innerHTML);

  // Remove one item.
  click(env, 'numberRecents', { recentRemove: '5574992' });
  html = env.getEl('numberRecents').innerHTML;
  check('remove deletes only that chip', !html.includes('5574992') && html.includes('9878724665'), html);

  // Clear all with visible confirmation.
  click(env, 'numberRecentsClear', {});
  check('clear hides block', env.getEl('numberRecentsBlock').hidden === true, 'hidden=' + env.getEl('numberRecentsBlock').hidden);
  check('clear empties storage list', storage._map.get('wordify.recents.number.v1') === '[]', String(storage._map.get('wordify.recents.number.v1')));
  check('clear confirmed via live status', env.getEl('copyStatus').textContent === 'Recent searches cleared.', env.getEl('copyStatus').textContent);
  check('words recents survive number clear', env.getEl('wordsRecents').innerHTML.includes('55PIZZA'), env.getEl('wordsRecents').innerHTML);

  // Throwing storage: submits still work, nothing crashes.
  const throwing = { getItem: () => { throw new Error('denied'); }, setItem: () => { throw new Error('denied'); } };
  env = boot(throwing);
  await env.ctx.__ready;
  await submit(env, 'numberForm', 'numberInput', '9878724665');
  check('throwing storage: conversion still renders', env.getEl('numberResult').innerHTML.includes('9878SCHOOL'), env.getEl('numberResult').innerHTML);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS recent-searches scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_recent_searches_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
