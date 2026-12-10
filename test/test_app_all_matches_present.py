"""Display sorting/highlight/filter of All wordifications (#164)."""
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
function bigWords() {
  const letters = ['a', 'b', 'c'];
  const words = [];
  for (const a of letters) for (const b of letters) words.push(a + b);
  for (const a of letters) for (const b of letters) for (const c of letters) words.push(a + b + c);
  words.push('school', 'train', 'strain', 'pizza');
  return words;
}
function boot() {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const ctx = {
    document: { getElementById: getEl, addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
    window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:' } },
    navigator: { clipboard: { writeText: async () => {} } },
    console: { error: () => {}, log: console.log, warn: () => {} },
    fetch: async () => ({ ok: true, status: 200, json: async () => bigWords() }),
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
function chipTexts(html) {
  const out = [];
  let i = 0;
  while (true) {
    const start = html.indexOf('<span class="chip"', i);
    if (start < 0) break;
    const openEnd = html.indexOf('>', start);
    let depth = 1; let j = openEnd + 1;
    while (j < html.length && depth > 0) {
      const nextOpen = html.indexOf('<span', j);
      const nextClose = html.indexOf('</span>', j);
      if (nextClose < 0) break;
      if (nextOpen !== -1 && nextOpen < nextClose) { depth++; j = nextOpen + 5; }
      else { depth--; if (depth === 0) { out.push(html.slice(openEnd + 1, nextClose).replace(/<[^>]+>/g, '')); j = nextClose + 7; break; } j = nextClose + 7; }
    }
    i = j;
  }
  return out;
}
function matchLens(html) {
  return [...html.matchAll(/<span class="match-len">\((\d+)\)<\/span>/g)].map(m => Number(m[1]));
}

(async () => {
  const env = boot();
  await env.ctx.__ready;
  env.getEl('numberInput').value = '9878724665';
  await env.getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  let html = env.getEl('numberResult').innerHTML;
  check('best unchanged', html.includes('<div class="best-match">9878SCHOOL</div>'), html.slice(0, 200));
  check('highlight markup present', html.includes('<span class="match-highlight">STRAIN</span>') || html.includes('<span class="match-highlight">TRAIN</span>'), html);
  check('length shown per chip', matchLens(html).length === chipTexts(html).length && matchLens(html).length > 0, JSON.stringify(matchLens(html)));
  check('filter row hidden for <=8 others', env.getEl('allFilterRow').hidden === true, 'hidden=' + env.getEl('allFilterRow').hidden);

  env.getEl('numberInput').value = '2222222';
  await env.getEl('numberForm').listeners['submit'][0]({ preventDefault() {} });
  html = env.getEl('numberResult').innerHTML;
  check('filter row visible for >8 others', env.getEl('allFilterRow').hidden === false, 'hidden=' + env.getEl('allFilterRow').hidden);
  const lens = matchLens(html);
  const nonIncreasing = lens.every((v, i) => i === 0 || v <= lens[i - 1]);
  check('display sorted by matched length desc', nonIncreasing && lens.length >= 20, JSON.stringify(lens));

  // Live filter narrows chips.
  env.getEl('allFilterInput').value = 'aaa';
  (env.getEl('allFilterInput').listeners['input'] || []).forEach(f => f({}));
  html = env.getEl('numberResult').innerHTML;
  const filteredTexts = chipTexts(html);
  check('filter narrows to substring matches', filteredTexts.length > 0 && filteredTexts.every(t => t.toLowerCase().includes('aaa')), JSON.stringify(filteredTexts.slice(0, 5)) + ' count=' + filteredTexts.length);
  check('filter label shows matching count', /matching/.test(html), html.slice(0, 400));

  // Clearing filter restores the full (paginated) list.
  env.getEl('allFilterInput').value = '';
  (env.getEl('allFilterInput').listeners['input'] || []).forEach(f => f({}));
  html = env.getEl('numberResult').innerHTML;
  check('clearing filter restores page', chipTexts(html).length === 20, 'chips=' + chipTexts(html).length);

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS all-matches-present scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_all_matches_present_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
