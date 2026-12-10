"""Side-by-side comparison pinning (#201), Node vm harness."""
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
  const state = { copiedText: null };
  const ctx = {
    document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
    window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
    navigator: { clipboard: { writeText: async (t) => { state.copiedText = t; } } },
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
  return { ctx, getEl, state };
}
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
const tick = () => new Promise(r => setTimeout(r, 20));
async function submitNumber(env, value) {
  env.getEl('numberInput').value = value;
  await env.getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
}
function click(env, id, dataset) {
  (env.getEl(id).listeners['click'] || []).forEach(f => f({ target: { dataset } }));
}
function cardCount(env) {
  return (env.getEl('compareGrid').innerHTML.match(/compare-card/g) || []).length / 1;
}

(async () => {
  const storage = fakeStorage();
  let env = boot(storage);
  await env.ctx.__ready;
  check('tray hidden initially', env.getEl('compareTray').hidden === true, 'hidden=' + env.getEl('compareTray').hidden);

  await submitNumber(env, '9878724665');
  check('pin buttons rendered (best + chips)', env.getEl('numberResult').innerHTML.includes('data-compare-pin="9878SCHOOL"') && env.getEl('numberResult').innerHTML.includes('data-compare-pin="987TRAIN65"'), env.getEl('numberResult').innerHTML.slice(0, 400));

  click(env, 'numberResult', { comparePin: '9878SCHOOL' });
  let grid = env.getEl('compareGrid').innerHTML;
  check('best pinned with details', grid.includes('9878SCHOOL') && grid.includes('Number: 9878724665') && grid.includes('Word length: 6'), grid);
  check('tray visible after pin', env.getEl('compareTray').hidden === false, 'hidden=' + env.getEl('compareTray').hidden);

  click(env, 'numberResult', { comparePin: '987TRAIN65' });
  grid = env.getEl('compareGrid').innerHTML;
  check('second pin added', grid.includes('987TRAIN65') && grid.includes('9878SCHOOL'), grid);

  click(env, 'numberResult', { comparePin: '98STRAIN65' });
  grid = env.getEl('compareGrid').innerHTML;
  check('third pin replaces oldest', !grid.includes('9878SCHOOL') && grid.includes('98STRAIN65') && grid.includes('987TRAIN65'), grid);
  check('replaced notice visible', env.getEl('compareNotice').textContent.includes('replaced'), env.getEl('compareNotice').textContent);

  click(env, 'numberResult', { comparePin: '98STRAIN65' });
  check('duplicate pin notice, still two cards', env.getEl('compareNotice').textContent.includes('already pinned'), env.getEl('compareNotice').textContent);

  // Tray actions: copy + transfer from a card.
  click(env, 'compareGrid', { copy: '98STRAIN65' });
  await tick();
  check('card copy payload', env.state.copiedText === '98STRAIN65', String(env.state.copiedText));
  click(env, 'compareGrid', { transferTarget: 'panel-words', value: '98STRAIN65' });
  check('card transfer fills words input', env.getEl('wordsInput').value === '98STRAIN65', env.getEl('wordsInput').value);

  // Persistence across reload.
  env = boot(storage);
  await env.ctx.__ready;
  check('pins persist across reload', env.getEl('compareGrid').innerHTML.includes('98STRAIN65'), env.getEl('compareGrid').innerHTML);

  // Remove both cards.
  click(env, 'compareGrid', { compareRemove: '0' });
  click(env, 'compareGrid', { compareRemove: '0' });
  check('tray hidden after removing all', env.getEl('compareTray').hidden === true, 'hidden=' + env.getEl('compareTray').hidden);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS compare-pinning scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_compare_pinning_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
