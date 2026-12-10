"""Keyboard shortcuts Alt+1/Alt+2/Esc (#196), Node vm harness."""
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
    this.disabled = false; this.hidden = true; this.focused = false; this.blurred = false;
    this.tagName = 'DIV';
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
  blur() { this.blurred = true; }
  querySelectorAll() { return []; }
  querySelector() { return null; }
  closest() { return null; }
  dispatchEvent() { return true; }
  requestSubmit() {}
}
const byId = new Map();
const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
const docListeners = {};
const ctx = {
  document: {
    getElementById: getEl,
    addEventListener: (t, fn) => { (docListeners[t] = docListeners[t] || []).push(fn); },
    querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div'),
  },
  window: { matchMedia: () => ({ matches: true }), location: { protocol: 'http:', search: '', pathname: '/index.html', hash: '' } },
  navigator: { clipboard: { writeText: async () => {} } },
  console: { error: () => {}, log: console.log, warn: () => {} },
  fetch: async () => ({ ok: true, status: 200, json: async () => ['school'] }),
  setTimeout, clearTimeout,
  Event: class { constructor(t) { this.type = t; } },
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(trieSrc, ctx);
vm.runInContext(wordifierSrc, ctx);
vm.runInContext(appSrc, ctx);

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function keydown(props) {
  const ev = Object.assign({ preventDefault() { this.defaultPrevented = true; } }, props);
  (docListeners['keydown'] || []).forEach(f => f(ev));
  return ev;
}
const body = { tagName: 'BODY' };
const numInput = getEl('numberInput');
const wordsInput = getEl('wordsInput');
numInput.tagName = 'INPUT';
wordsInput.tagName = 'INPUT';

const ev1 = keydown({ altKey: true, code: 'Digit1', target: body });
check('Alt+1 focuses number input', numInput.focused === true, 'focused=' + numInput.focused);
check('Alt+1 prevents default', ev1.defaultPrevented === true, 'prevented=' + ev1.defaultPrevented);

numInput.focused = false;
keydown({ altKey: true, code: 'Numpad2', target: body });
check('Alt+Numpad2 focuses words input', wordsInput.focused === true, 'focused=' + wordsInput.focused);

// While typing in a field, shortcuts must not hijack.
numInput.focused = false;
wordsInput.focused = false;
keydown({ altKey: true, code: 'Digit1', target: wordsInput });
check('typing guard: Alt+1 ignored inside words field', numInput.focused === false && wordsInput.focused === false, 'num=' + numInput.focused + ' words=' + wordsInput.focused);

// Without Alt, plain Digit1 does nothing.
keydown({ code: 'Digit2', target: body });
check('no Alt: no shortcut', wordsInput.focused === false, 'focused=' + wordsInput.focused);

// Escape in number input returns focus to its tab.
keydown({ key: 'Escape', target: numInput });
check('Esc in number field focuses tab-number', getEl('tab-number').focused === true, 'focused=' + getEl('tab-number').focused);

// Escape in words input returns focus to its tab.
keydown({ key: 'Escape', target: wordsInput });
check('Esc in words field focuses tab-words', getEl('tab-words').focused === true, 'focused=' + getEl('tab-words').focused);

// Escape outside inputs is a no-op (no crash, no focus moves recorded beyond tabs above).
keydown({ key: 'Escape', target: body });

if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
console.log('PASS keyboard-shortcut scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_keyboard_shortcuts_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_shortcuts_hint_visible_in_html():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "Keyboard shortcuts:" in html
    assert "Alt+1" in html and "Alt+2" in html and "Esc" in html
