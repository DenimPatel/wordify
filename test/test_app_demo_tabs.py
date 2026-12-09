"""APG tab semantics/keyboard for demo Number/Words tabs (issue #118).

Static checks parse index.html for tablist/tab/tabpanel wiring. The Node
harness runs real trie.js+wordifier.js+app.js in a vm DOM stub (following
test_app_mobile_nav.py) and checks aria-selected/roving tabindex/hidden
sync plus Arrow/Home/End with automatic activation and focus retention.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

HARNESS = r"""
const fs = require('fs'); const path = require('path'); const vm = require('vm');
const repo = process.argv[2];
const trieSrc = fs.readFileSync(path.join(repo, 'assets/js/trie.js'), 'utf8');
const wordifierSrc = fs.readFileSync(path.join(repo, 'assets/js/wordifier.js'), 'utf8');
const appSrc = fs.readFileSync(path.join(repo, 'assets/js/app.js'), 'utf8');
let activeEl = null;
class El {
  constructor(id) {
    this.id = id; this.listeners = {}; this.attrs = {}; this._cls = new Set();
    this.innerHTML = ''; this.value = ''; this.dataset = {}; this.style = {};
    this.hidden = false; this.children = [];
    let _text = '';
    Object.defineProperty(this, 'textContent', { get: () => _text, set: (v) => { _text = String(v); } });
    const cls = this._cls;
    this.classList = {
      add: (...c) => c.forEach(x => cls.add(x)), remove: (...c) => c.forEach(x => cls.delete(x)),
      toggle: (c, f) => { f === true ? cls.add(c) : f === false ? cls.delete(c) : (cls.has(c) ? cls.delete(c) : cls.add(c)); },
      contains: (c) => cls.has(c) };
  }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === 'hidden') this.hidden = true; }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; if (k === 'hidden') this.hidden = false; }
  contains(o) { return o === this || this.children.some(c => c.contains(o)); }
  focus() { activeEl = this; }
  querySelectorAll() { return []; } querySelector() { return null; }
  closest() { return null; } dispatchEvent() { return true; } requestSubmit() {}
  fire(t, ev = {}) { (this.listeners[t] || []).forEach(fn => fn(ev)); }
}
const byId = new Map();
const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
const tabNumber = new El('tab-number'); tabNumber.dataset.target = 'panel-number'; tabNumber.classList.add('active');
const tabWords = new El('tab-words'); tabWords.dataset.target = 'panel-words';
const panelNumber = getEl('panel-number'); panelNumber.classList.add('active');
const panelWords = getEl('panel-words');
const tabs = [tabNumber, tabWords]; const panels = [panelNumber, panelWords];
const ctx = {
  document: { getElementById: getEl, addEventListener: () => {}, querySelector: () => null,
    querySelectorAll: (s) => s === '.demo-tab' ? tabs : s === '.demo-panel' ? panels : [],
    createElement: () => new El('div') },
  window: { matchMedia: () => ({ matches: true }) },
  console: { error: () => {}, log: () => {}, warn: () => {} },
  fetch: async () => ({ ok: true, status: 200, json: async () => ['school', 'pizza'] }),
  setTimeout, clearTimeout, Event: class { constructor() {} },
};
ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(trieSrc, ctx); vm.runInContext(wordifierSrc, ctx); vm.runInContext(appSrc, ctx);
const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function state() { return tabs.map(t => t.id + ':sel=' + t.getAttribute('aria-selected') + ',tab=' + t.getAttribute('tabindex') + ',act=' + t.classList.contains('active')).join(' ') +
  ' panels=' + panels.map(p => p.id + ':act=' + p.classList.contains('active') + ',hid=' + (p.hidden || p.getAttribute('hidden') !== null)).join(' ') + ' focus=' + (activeEl && activeEl.id); }
function expectSelected(tab, label) {
  const other = tab === tabNumber ? tabWords : tabNumber;
  const panel = tab === tabNumber ? panelNumber : panelWords;
  const otherPanel = tab === tabNumber ? panelWords : panelNumber;
  check(label + ': selected', tab.getAttribute('aria-selected') === 'true' && other.getAttribute('aria-selected') === 'false', state());
  check(label + ': roving tabindex', tab.getAttribute('tabindex') === '0' && other.getAttribute('tabindex') === '-1', state());
  check(label + ': classes+hidden', tab.classList.contains('active') && !other.classList.contains('active') &&
    panel.classList.contains('active') && !panel.hidden && panel.getAttribute('hidden') === null &&
    !otherPanel.classList.contains('active') && (otherPanel.hidden || otherPanel.getAttribute('hidden') !== null), state());
}
function key(tab, k) { let prevented = false; tab.fire('keydown', { key: k, preventDefault: () => { prevented = true; } }); return prevented; }
expectSelected(tabNumber, 'initial');
// Mouse click switching unchanged.
tabWords.fire('click', {});
expectSelected(tabWords, 'click words');
// ArrowRight wraps words -> number, activates and focuses it.
check('ArrowRight: prevented', key(tabWords, 'ArrowRight') === true, state());
expectSelected(tabNumber, 'ArrowRight wrap');
check('ArrowRight: focus on tab', activeEl === tabNumber, state());
// ArrowLeft wraps number -> words.
check('ArrowLeft: prevented', key(tabNumber, 'ArrowLeft') === true, state());
expectSelected(tabWords, 'ArrowLeft wrap');
check('ArrowLeft: focus on tab', activeEl === tabWords, state());
// Home / End jump and activate.
key(tabWords, 'Home'); expectSelected(tabNumber, 'Home');
check('Home: focus first', activeEl === tabNumber, state());
key(tabNumber, 'End'); expectSelected(tabWords, 'End');
check('End: focus last', activeEl === tabWords, state());
// Non-tab keys (incl. Tab) are not intercepted or activation-changing.
check('Tab key: not prevented', key(tabWords, 'Tab') === false, state());
expectSelected(tabWords, 'Tab key untouched');
// Click back to default panel.
tabNumber.fire('click', {}); expectSelected(tabNumber, 'click number');
if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
console.log('PASS all demo-tab scenarios');
"""


def _attrs(tag):
    return dict(re.findall(r'([\w-]+)(?:="([^"]*)")?', tag))


def test_tab_semantics_static():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    failures = []
    m = re.search(r'<div[^>]*class="demo-tabs[^"]*"[^>]*>', html)
    if not m or _attrs(m.group(0)).get("role") != "tablist":
        failures.append("demo-tabs container missing role=tablist: " + (m.group(0) if m else "not found"))
    tabs = [_attrs(t) for t in re.findall(r'<button[^>]*class="[^"]*\bdemo-tab\b[^"]*"[^>]*>', html)]
    if len(tabs) != 2:
        failures.append(f"expected 2 demo tabs, got {len(tabs)}")
    expected = [("tab-number", "panel-number", "true", "0"), ("tab-words", "panel-words", "false", "-1")]
    for attrs, (tid, pid, selected, tab) in zip(tabs, expected):
        for key, want in [("id", tid), ("role", "tab"), ("aria-controls", pid),
                          ("aria-selected", selected), ("tabindex", tab)]:
            if attrs.get(key) != want:
                failures.append(f"tab {tid}: {key}={attrs.get(key)!r} want {want!r}")
        if attrs.get("data-target") != pid:
            failures.append(f"tab {tid}: data-target={attrs.get('data-target')!r} want {pid!r}")
    panels = {}
    for tag in re.findall(r'<div[^>]*class="[^"]*\bdemo-panel\b[^"]*"[^>]*>', html):
        a = _attrs(tag)
        panels[a.get("id")] = a
    for tid, pid, _s, _t in expected:
        a = panels.get(pid, {})
        if a.get("role") != "tabpanel":
            failures.append(f"panel {pid}: role={a.get('role')!r} want tabpanel")
        if a.get("aria-labelledby") != tid:
            failures.append(f"panel {pid}: aria-labelledby={a.get('aria-labelledby')!r} want {tid!r}")
    if "hidden" in panels.get("panel-number", {}):
        failures.append("default panel-number must not start hidden")
    if "hidden" not in panels.get("panel-words", {}):
        failures.append("inactive panel-words must start hidden")
    assert not failures, "\n".join(failures)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_demo_tab_keyboard_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
