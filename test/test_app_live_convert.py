"""Live-convert while typing (#154), Node vm harness with real timers."""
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
    this.disabled = false; this.focused = false;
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
  focus() { this.focused = true; }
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
function fireInput(getEl, id, value) {
  getEl(id).value = value;
  (getEl(id).listeners['input'] || []).forEach(f => f({}));
}

(async () => {
  // Debounce + render + no focus steal (instant dictionary).
  let env = boot(async () => ({ ok: true, status: 200, json: async () => ['school', 'train', 'strain', 'pizza'] }));
  await env.ctx.__ready;
  fireInput(env.getEl, 'numberInput', '9878724665');
  await tick(120);
  check('debounced: not rendered yet at 120ms', env.getEl('numberResult').innerHTML === '', JSON.stringify(env.getEl('numberResult').innerHTML));
  await tick(500);
  check('live number renders best', env.getEl('numberResult').innerHTML.includes('9878SCHOOL'), env.getEl('numberResult').innerHTML);
  check('live run does not steal focus (#169)', env.getEl('numberResult').focused === false, 'focused=' + env.getEl('numberResult').focused);
  check('live run clears busy', env.getEl('numberSubmit').disabled === false, 'disabled=' + env.getEl('numberSubmit').disabled);

  // Live empty: result clears without an error.
  fireInput(env.getEl, 'numberInput', '');
  await tick(500);
  check('live empty clears result', env.getEl('numberResult').innerHTML === '', JSON.stringify(env.getEl('numberResult').innerHTML));
  check('live empty shows no error', env.getEl('numberError').textContent === '', JSON.stringify(env.getEl('numberError').textContent));

  // Words live: renders, no focus steal.
  fireInput(env.getEl, 'wordsInput', '55PIZZA');
  await tick(500);
  check('live words renders digits', env.getEl('wordsResult').innerHTML.includes('5574992'), env.getEl('wordsResult').innerHTML);
  check('live words does not steal focus', env.getEl('wordsResult').focused === false, 'focused=' + env.getEl('wordsResult').focused);

  // Explicit submit still focuses (#169 preserved).
  env.getEl('numberInput').value = '9878724665';
  await env.getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  check('submit still focuses result', env.getEl('numberResult').focused === true, 'focused=' + env.getEl('numberResult').focused);

  // Stale live result dropped: slow dictionary, second typing wins.
  const slowFetch = () => new Promise(res => setTimeout(() =>
    res({ ok: true, status: 200, json: async () => ['school', 'pizza'] }), 900));
  env = boot(slowFetch);
  fireInput(env.getEl, 'numberInput', '9878724665');
  await tick(450); // first live run started (~300ms), awaiting dictionary
  fireInput(env.getEl, 'numberInput', '5574992');
  await tick(1400); // both runs pass the await; only the newest may render
  const staleHtml = env.getEl('numberResult').innerHTML;
  check('stale dropped: newest (PIZZA) rendered', staleHtml.includes('55PIZZA'), staleHtml.slice(0, 200));
  check('stale dropped: SCHOOL best never rendered last', !staleHtml.includes('<div class="best-match">9878SCHOOL</div>'), staleHtml.slice(0, 200));

  // Words panel ungated: renders while dictionary fetch still pending.
  let fetchSettled = false;
  const slowerFetch = () => new Promise(res => setTimeout(() => {
    fetchSettled = true;
    res({ ok: true, status: 200, json: async () => ['school'] });
  }, 1800));
  env = boot(slowerFetch);
  fireInput(env.getEl, 'wordsInput', '55PIZZA');
  await tick(600);
  check('words live renders before dictionary settles (#138)', env.getEl('wordsResult').innerHTML.includes('5574992') && fetchSettled === false,
    env.getEl('wordsResult').innerHTML + ' settled=' + fetchSettled);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS live-convert scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_live_convert_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
