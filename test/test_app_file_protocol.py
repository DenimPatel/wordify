"""file:// guidance for the web demo (assets/js/app.js, issue #78).

Runs the real trie.js + wordifier.js + app.js in Node's `vm` with a
minimal DOM stub. On file:// the demo must show serve-over-http guidance
without attempting fetch('data/words.json'); over http(s) the fetch and
default conversion (9878724665 -> 9878SCHOOL) are unchanged.
"""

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
    this.id = id;
    this.listeners = {};
    this._cls = new Set();
    this.innerHTML = '';
    this.value = '';
    this.dataset = {};
    this.style = {};
    let _text = '';
    Object.defineProperty(this, 'textContent', {
      get: () => _text,
      set: (v) => {
        _text = String(v);
        this.innerHTML = _text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      },
    });
    const cls = this._cls;
    this.classList = {
      add: (...c) => c.forEach(x => cls.add(x)),
      remove: (...c) => c.forEach(x => cls.delete(x)),
      toggle: (c, force) => { if (force === true) cls.add(c); else if (force === false) cls.delete(c); else cls.has(c) ? cls.delete(c) : cls.add(c); },
      contains: (c) => cls.has(c),
    };
  }
  addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); }
  setAttribute(k, v) { (this.attrs = this.attrs || {})[k] = String(v); }
  getAttribute(k) { return this.attrs && k in this.attrs ? this.attrs[k] : null; }
  contains(other) { return other === this; }
  focus() {}
  querySelectorAll() { return []; }
  querySelector() { return null; }
  closest() { return null; }
  dispatchEvent() { return true; }
  requestSubmit() {}
}

function makeContext(protocol) {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const fetchCalls = [];
  const ctx = {
    document: {
      getElementById: getEl,
      addEventListener: () => {},
      querySelectorAll: () => [],
      querySelector: () => null,
      createElement: () => new El('div'),
    },
    window: { matchMedia: () => ({ matches: true }), location: { protocol } },
    location: { protocol },
    console: { error: () => {}, log: () => {}, warn: () => {} },
    fetch: async (url) => {
      fetchCalls.push(String(url));
      return { ok: true, status: 200, json: async () => ['school', 'train', 'strain'] };
    },
    setTimeout, clearTimeout,
    Event: class { constructor(type) { this.type = type; } },
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady;', ctx);
  return { ctx, getEl, fetchCalls };
}

const flush = () => new Promise(r => setTimeout(r, 30));
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function isGuide(text) { return /python3 -m http\.server/.test(text) && !/refresh and try again/i.test(text); }

async function fileScenario() {
  const { ctx, getEl, fetchCalls } = makeContext('file:');
  await ctx.__ready;
  await flush();
  check('file: no fetch attempt', fetchCalls.length === 0, JSON.stringify(fetchCalls));
  const numLoadErr = getEl('numberError');
  check('file: #numberError visible with serve guidance',
    numLoadErr.classList.contains('visible') && isGuide(numLoadErr.textContent),
    'text=' + JSON.stringify(numLoadErr.textContent) + ' classes=' + JSON.stringify([...numLoadErr._cls]));
  // #151: the Words panel is static (#138), so over file:// it shows no
  // dictionary-load error and #wordsInput carries no aria-invalid.
  const wordsLoadErr = getEl('wordsError');
  check('file: #151 #wordsError has no dictionary-load error on load',
    !wordsLoadErr.classList.contains('visible') && wordsLoadErr.textContent === '' &&
    !isGuide(wordsLoadErr.textContent) &&
    getEl('wordsInput').getAttribute('aria-invalid') !== 'true',
    'text=' + JSON.stringify(wordsLoadErr.textContent) + ' classes=' + JSON.stringify([...wordsLoadErr._cls]));
  // Submit over file:// must keep the guidance, not the refresh advice.
  getEl('numberInput').value = '9878724665';
  const handler = getEl('numberForm').listeners['submit'][0];
  check('file: submit handler registered', typeof handler === 'function', 'no submit listener');
  if (handler) await handler({ preventDefault() {} });
  const numErr = getEl('numberError');
  check('file: submit keeps serve guidance', isGuide(numErr.textContent), numErr.textContent);
  // #138 criterion 4 + #151: Words->Number is static, so over file://
  // it converts locally (wordifier null); #wordsError never carried
  // the serve guidance, while the Number panel above keeps it (#78).
  getEl('wordsInput').value = '55PIZZA';
  const wordsHandler = getEl('wordsForm').listeners['submit'][0];
  check('file: words submit handler registered', typeof wordsHandler === 'function', 'no submit listener');
  if (wordsHandler) await wordsHandler({ preventDefault() {} });
  check('file: words 55PIZZA -> 5574992 without dictionary', getEl('wordsResult').innerHTML.includes('5574992'), getEl('wordsResult').innerHTML);
  const wordsErr = getEl('wordsError');
  check('file: wordsError cleared after words submit',
    !wordsErr.classList.contains('visible') && wordsErr.textContent === '' && !isGuide(wordsErr.textContent) &&
    getEl('wordsInput').getAttribute('aria-invalid') !== 'true',
    'text=' + JSON.stringify(wordsErr.textContent));
  check('file: numberError still keeps serve guidance after words submit', isGuide(getEl('numberError').textContent), getEl('numberError').textContent);
}

async function httpScenario() {
  const { ctx, getEl, fetchCalls } = makeContext('http:');
  await ctx.__ready;
  await flush();
  check('http: fetch attempted once', fetchCalls.length === 1 && /words\.json/.test(fetchCalls[0]), JSON.stringify(fetchCalls));
  getEl('numberInput').value = '9878724665';
  const handler = getEl('numberForm').listeners['submit'][0];
  check('http: submit handler registered', typeof handler === 'function', 'no submit listener');
  if (handler) await handler({ preventDefault() {} });
  const result = getEl('numberResult');
  check('http: 9878724665 -> 9878SCHOOL', result.innerHTML.includes('9878SCHOOL'), result.innerHTML);
  const numErr = getEl('numberError');
  check('http: no serve guidance shown', !/http\.server/.test(numErr.textContent), numErr.textContent);
  getEl('wordsInput').value = '55PIZZA';
  const wordsHandler = getEl('wordsForm').listeners['submit'][0];
  if (wordsHandler) await wordsHandler({ preventDefault() {} });
  check('http: words 55PIZZA -> 5574992', getEl('wordsResult').innerHTML.includes('5574992'), getEl('wordsResult').innerHTML);
}

(async () => {
  await fileScenario();
  await httpScenario();
  if (failures.length) {
    console.error('FAIL\n' + failures.join('\n'));
    process.exit(1);
  }
  console.log('PASS file-protocol scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_file_protocol_guidance(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
