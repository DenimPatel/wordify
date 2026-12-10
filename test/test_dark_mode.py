"""Dark mode via system preference + manual cycle (#170)."""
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


def _dark_vars():
    block = re.search(r'html\[data-theme="dark"\]\s*\{(.*?)\}', CSS, re.S)
    assert block, "manual dark token block missing"
    return dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})", block.group(1)))


def test_dark_text_pairs_meet_aa():
    variables = _dark_vars()
    pairs = [
        ("--ink", "--surface"), ("--ink", "--bg"), ("--ink", "--bg-alt"),
        ("--ink-soft", "--surface"), ("--ink-soft", "--bg-alt"),
        ("--muted", "--surface"), ("--muted", "--bg"), ("--muted", "--bg-alt"),
        ("--accent-ink", "--accent-tint"),
    ]
    for fg_name, bg_name in pairs:
        ratio = _ratio(variables[fg_name], variables[bg_name])
        assert ratio >= 4.5, (fg_name, bg_name, round(ratio, 2))
    # Primary button (white on dark accent) and dark error red.
    assert _ratio("#FFFFFF", "#1E7A5C") >= 4.5
    assert _ratio("#FFA08A", variables["--surface"]) >= 4.5


def test_dark_blocks_present_and_hc_wins_order():
    assert "@media (prefers-color-scheme: dark)" in CSS
    assert 'html[data-theme="dark"]' in CSS
    assert 'html[data-theme="light"]' in CSS
    # High-contrast block must come after theme blocks so it wins
    # equal-specificity ties when both are active (#202 interplay).
    assert CSS.index('html[data-contrast="high"]') > CSS.index('html[data-theme="dark"]')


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
    window: { matchMedia: () => ({ matches: false }), location: { protocol: 'http:' } },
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
function click(env) { (env.getEl('themeToggle').listeners['click'] || []).forEach(f => f({})); }
function state(env) {
  return { theme: env.documentElement.dataset.theme, pressed: env.getEl('themeToggle').getAttribute('aria-pressed'), label: env.getEl('themeToggle').textContent };
}

const storage = fakeStorage();
let env = boot(storage);
let s = state(env);
check('default: system (no data-theme, unpressed)', s.theme === undefined && s.pressed === 'false' && s.label === 'Theme: System', JSON.stringify(s));
click(env);
s = state(env);
check('cycle 1: light pressed', s.theme === 'light' && s.pressed === 'true' && s.label === 'Theme: Light', JSON.stringify(s));
check('cycle 1: persisted light', storage._map.get('wordify.theme.v1') === 'light', String(storage._map.get('wordify.theme.v1')));
click(env);
s = state(env);
check('cycle 2: dark pressed', s.theme === 'dark' && s.pressed === 'true' && s.label === 'Theme: Dark', JSON.stringify(s));
click(env);
s = state(env);
check('cycle 3: back to system', s.theme === undefined && s.pressed === 'false', JSON.stringify(s));
click(env);
click(env);
env = boot(storage);
s = state(env);
check('reload: dark restored from storage', s.theme === 'dark' && s.label === 'Theme: Dark', JSON.stringify(s));

if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
console.log('PASS dark-mode scenarios');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_dark_mode_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_theme_toggle_in_header():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    header = html.split("</header>")[0]
    assert 'id="themeToggle"' in header
    assert 'id="contrastToggle"' in header
