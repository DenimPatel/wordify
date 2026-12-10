"""Manual high-contrast theme toggle (#202): token ratios + wiring."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")


def _luminance(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        channel / 12.92 if channel <= 0.03928
        else ((channel + 0.055) / 1.055) ** 2.4
        for channel in rgb
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _ratio(foreground, background):
    first, second = _luminance(foreground), _luminance(background)
    hi, lo = max(first, second), min(first, second)
    return (hi + 0.05) / (lo + 0.05)


def _high_contrast_vars():
    block = re.search(r'html\[data-contrast="high"\]\s*\{(.*?)\}', CSS, re.S)
    assert block, "high-contrast token block missing"
    return dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})", block.group(1)))


def test_high_contrast_text_pairs_exceed_aa():
    variables = _high_contrast_vars()
    pairs = [
        ("--muted", "--surface"),
        ("--muted", "--bg"),
        ("--muted", "--bg-alt"),
        ("--ink-soft", "--bg-alt"),
        ("--accent-ink", "--accent-tint"),
        ("--ink", "--surface"),
    ]
    for fg_name, bg_name in pairs:
        ratio = _ratio(variables[fg_name], variables[bg_name])
        assert ratio >= 7.0, (fg_name, bg_name, round(ratio, 2))


def test_high_contrast_notfound_and_placeholder():
    assert _ratio("#7C2A17", "#F8DCD4") >= 7.0
    assert 'html[data-contrast="high"] ::placeholder{color:#2E2E2E;opacity:1;}' in CSS
    assert 'html[data-contrast="high"] .trie-result.notfound{background:#F8DCD4;color:#7C2A17;}' in CSS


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
function click(env) { (env.getEl('contrastToggle').listeners['click'] || []).forEach(f => f({})); }

const storage = fakeStorage();
let env = boot(storage);
check('default: standard unpressed', env.documentElement.dataset.contrast === 'standard' && env.getEl('contrastToggle').getAttribute('aria-pressed') === 'false',
  JSON.stringify(env.documentElement.dataset) + ' pressed=' + env.getEl('contrastToggle').getAttribute('aria-pressed'));
click(env);
check('toggle: high applied + pressed', env.documentElement.dataset.contrast === 'high' && env.getEl('contrastToggle').getAttribute('aria-pressed') === 'true',
  JSON.stringify(env.documentElement.dataset));
check('toggle: persisted', storage._map.get('wordify.contrast.v1') === 'high', String(storage._map.get('wordify.contrast.v1')));
env = boot(storage);
check('reload: high restored', env.documentElement.dataset.contrast === 'high', JSON.stringify(env.documentElement.dataset));
click(env);
check('toggle back: standard persisted', env.documentElement.dataset.contrast === 'standard' && storage._map.get('wordify.contrast.v1') === 'standard',
  JSON.stringify(env.documentElement.dataset));
env = boot(null);
click(env);
check('no storage: toggle still applies', env.documentElement.dataset.contrast === 'high', JSON.stringify(env.documentElement.dataset));

if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
console.log('PASS contrast-toggle scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_contrast_toggle_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_header_toggle_present():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert 'id="contrastToggle"' in html and 'aria-pressed="false"' in html
