"""Mobile nav semantics for the web demo (assets/js/app.js, index.html, style.css).

No JS test runner exists in this repo, so this runs the real
trie.js + wordifier.js + app.js in Node's `vm` with a minimal DOM stub
following test_app_empty_submit.py, plus static checks on the HTML/CSS.
Covers issue #89: #menuBtn exposes aria-expanded/aria-controls, Esc
closes and refocuses the button, outside/link clicks close, and the
closed mobile nav is visibility:hidden (not tabbable / not in the AT
tree) while open it is fully visible; the icon reflects open state.
"""

import re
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

let activeEl = null;

class El {
  constructor(id) {
    this.id = id;
    this.listeners = {};
    this._cls = new Set();
    this.attrs = {};
    this.children = [];
    this.innerHTML = '';
    this.value = '';
    this.dataset = {};
    this.style = {};
    let _text = '';
    Object.defineProperty(this, 'textContent', {
      get: () => _text,
      set: (v) => { _text = String(v); },
    });
    const cls = this._cls;
    this.classList = {
      add: (...c) => c.forEach(x => cls.add(x)),
      remove: (...c) => c.forEach(x => cls.delete(x)),
      toggle: (c, force) => {
        if (force === true) cls.add(c);
        else if (force === false) cls.delete(c);
        else cls.has(c) ? cls.delete(c) : cls.add(c);
      },
      contains: (c) => cls.has(c),
    };
  }
  addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  contains(other) {
    if (other === this) return true;
    return this.children.some(c => c.contains(other));
  }
  focus() { activeEl = this; }
  querySelectorAll(sel) { return sel === 'a' ? this.children : []; }
  querySelector() { return null; }
  closest() { return null; }
  dispatchEvent() { return true; }
  requestSubmit() {}
  fire(type, ev = {}) {
    (this.listeners[type] || []).forEach(fn => fn(ev));
  }
}

function makeContext() {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const docListeners = {};
  // Pre-build navLinks with links so app.js wiring sees them
  const navLinks = getEl('navLinks');
  const link1 = new El('link-demo'); const link2 = new El('link-how');
  navLinks.children = [link1, link2];
  const ctx = {
    document: {
      getElementById: getEl,
      addEventListener: (t, fn) => { (docListeners[t] = docListeners[t] || []).push(fn); },
      querySelectorAll: () => [],
      querySelector: () => null,
      createElement: () => new El('div'),
      activeElement: null,
    },
    window: { matchMedia: () => ({ matches: true, addEventListener() {}, addListener() {} }) },
    console: { error: () => {}, log: () => {}, warn: () => {} },
    fetch: async () => ({
      ok: true, status: 200,
      json: async () => ['school', 'pizza'],
    }),
    setTimeout, clearTimeout,
    Event: class { constructor(type) { this.type = type; } },
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc, ctx);
  return { ctx, getEl, docListeners, link1 };
}

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }

function state(getEl) {
  return 'open=' + getEl('navLinks').classList.contains('open') +
    ' expanded=' + JSON.stringify(getEl('menuBtn').getAttribute('aria-expanded'));
}
function docFire(docListeners, type, ev) {
  (docListeners[type] || []).forEach(fn => fn(ev));
}

const { getEl, docListeners, link1 } = makeContext();
const menuBtn = getEl('menuBtn');
const navLinks = getEl('navLinks');
const outside = new El('outside');

// Initially closed, aria-expanded=false
check('initial closed', !navLinks.classList.contains('open') &&
  menuBtn.getAttribute('aria-expanded') === 'false', state(getEl));

// Open via button; a bubbling document click on the button must not re-close
menuBtn.fire('click', { target: menuBtn });
docFire(docListeners, 'click', { target: menuBtn });
check('open via button', navLinks.classList.contains('open') &&
  menuBtn.getAttribute('aria-expanded') === 'true', state(getEl));

// Document click inside nav (bubbling from a link) does not close by itself
docFire(docListeners, 'click', { target: link1 });
check('inside click keeps open', navLinks.classList.contains('open'), state(getEl));

// Link click closes (existing behaviour kept)
link1.fire('click', { target: link1 });
check('link click closes', !navLinks.classList.contains('open') &&
  menuBtn.getAttribute('aria-expanded') === 'false', state(getEl));

// Reopen, then Esc closes and returns focus to menuBtn
menuBtn.fire('click', { target: menuBtn });
check('reopen', navLinks.classList.contains('open'), state(getEl));
activeEl = null;
docFire(docListeners, 'keydown', { key: 'Escape' });
check('Esc closes', !navLinks.classList.contains('open') &&
  menuBtn.getAttribute('aria-expanded') === 'false', state(getEl));
check('Esc refocuses button', activeEl === menuBtn, 'active=' + (activeEl && activeEl.id));

// Reopen, then outside click closes
menuBtn.fire('click', { target: menuBtn });
docFire(docListeners, 'click', { target: outside });
check('outside click closes', !navLinks.classList.contains('open') &&
  menuBtn.getAttribute('aria-expanded') === 'false', state(getEl));

// Toggle via button closes again
menuBtn.fire('click', { target: menuBtn });
menuBtn.fire('click', { target: menuBtn });
check('toggle closes', !navLinks.classList.contains('open') &&
  menuBtn.getAttribute('aria-expanded') === 'false', state(getEl));

if (failures.length) {
  console.error('FAIL\n' + failures.join('\n'));
  process.exit(1);
}
console.log('PASS all mobile-nav scenarios');
"""


def _static_checks():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    failures = []
    btn = re.search(r'id="menuBtn"[^>]*', html)
    tag = btn.group(0) if btn else ""
    if 'aria-expanded="false"' not in tag:
        failures.append("menuBtn missing aria-expanded=false: " + tag)
    if 'aria-controls="navLinks"' not in tag:
        failures.append("menuBtn missing aria-controls=navLinks: " + tag)
    # Closed mobile nav must be visibility:hidden; open must restore it.
    mobile = css[css.find("@media (max-width:640px)"):]
    if not re.search(r"nav\.links\{[^}]*visibility:hidden", mobile):
        failures.append("closed mobile nav.links lacks visibility:hidden")
    if not re.search(r"nav\.links\.open\{[^}]*visibility:visible", mobile):
        failures.append("open mobile nav.links lacks visibility:visible")
    if '[aria-expanded="true"]' not in css:
        failures.append("no menu-btn icon rule keyed on aria-expanded=true")
    return failures


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_mobile_nav_semantics(tmp_path):
    failures = _static_checks()
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        failures.append("node harness exit %d:\n%s%s" % (result.returncode, result.stdout, result.stderr))
    assert not failures, "\n".join(failures)
