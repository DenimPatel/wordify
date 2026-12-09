"""Accessible names / error state for the demo inputs (issue #84).

Static checks parse index.html for real <label for=...>, aria-describedby
hint links and the words-input attributes. The Node harness runs the real
app.js in a DOM stub (following test_app_empty_submit.py) and checks that
errors set aria-invalid (with error+hint describedby) and that success
removes it.
"""

import shutil
import subprocess
from html.parser import HTMLParser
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
    this.id = id; this.listeners = {}; this.attrs = {};
    this._cls = new Set(); this.innerHTML = ''; this.value = '';
    this.dataset = {}; this.style = {};
    let _text = '';
    Object.defineProperty(this, 'textContent', {
      get: () => _text,
      set: (v) => { _text = String(v);
        this.innerHTML = _text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); },
    });
    const cls = this._cls;
    this.classList = {
      add: (...c) => c.forEach(x => cls.add(x)),
      remove: (...c) => c.forEach(x => cls.delete(x)),
      toggle: (c, f) => { f === true ? cls.add(c) : f === false ? cls.delete(c) : (cls.has(c) ? cls.delete(c) : cls.add(c)); },
      contains: (c) => cls.has(c),
    };
  }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; }
  contains() { return false; }
  focus() {}
  querySelectorAll() { return []; }
  querySelector() { return null; }
  closest() { return null; }
  dispatchEvent() { return true; }
  requestSubmit() {}
}

const byId = new Map();
const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
const ctx = {
  document: { getElementById: getEl, addEventListener: () => {},
    querySelectorAll: () => [], querySelector: () => null,
    createElement: () => new El('div') },
  window: { matchMedia: () => ({ matches: true }) },
  console: { error: () => {}, log: () => {}, warn: () => {} },
  fetch: async () => ({ ok: true, status: 200,
    json: async () => ['school', 'train', 'strain', 'pizza'] }),
  setTimeout, clearTimeout,
  Event: class { constructor() {} },
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(trieSrc, ctx);
vm.runInContext(wordifierSrc, ctx);
vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady;', ctx);

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function describedby(el) { return (el.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean); }
async function submit(formId, inputId, value) {
  getEl(inputId).value = value;
  const handler = getEl(formId).listeners['submit'][0];
  check(formId + ': handler', typeof handler === 'function', 'no submit listener');
  if (handler) await handler({ preventDefault() {} });
}

(async () => {
  await ctx.__ready;
  // Invalid number: aria-invalid set, describedby includes hint + error.
  await submit('numberForm', 'numberInput', 'abcdefgh');
  const num = getEl('numberInput');
  check('number invalid: aria-invalid=true', num.getAttribute('aria-invalid') === 'true',
    'attrs=' + JSON.stringify(num.attrs));
  check('number invalid: describedby has hint+error',
    describedby(num).includes('numberHint') && describedby(num).includes('numberError'),
    'describedby=' + JSON.stringify(describedby(num)));

  // Valid number: aria-invalid removed (attribute absent), hint retained.
  await submit('numberForm', 'numberInput', '9878724665');
  check('number valid: result shown', getEl('numberResult').innerHTML.includes('9878SCHOOL'),
    getEl('numberResult').innerHTML);
  check('number valid: aria-invalid removed', num.getAttribute('aria-invalid') === null,
    'attrs=' + JSON.stringify(num.attrs));
  check('number valid: describedby back to hint only',
    describedby(num).includes('numberHint') && !describedby(num).includes('numberError'),
    'describedby=' + JSON.stringify(describedby(num)));

  // Empty words submit: aria-invalid set with hint+error describedby.
  await submit('wordsForm', 'wordsInput', '');
  const words = getEl('wordsInput');
  check('words empty: aria-invalid=true', words.getAttribute('aria-invalid') === 'true',
    'attrs=' + JSON.stringify(words.attrs));
  check('words empty: describedby has hint+error',
    describedby(words).includes('wordsHint') && describedby(words).includes('wordsError'),
    'describedby=' + JSON.stringify(describedby(words)));

  // Valid words submit: aria-invalid removed.
  await submit('wordsForm', 'wordsInput', '55PIZZA');
  check('words valid: result shown', getEl('wordsResult').innerHTML.includes('5574992'),
    getEl('wordsResult').innerHTML);
  check('words valid: aria-invalid removed', words.getAttribute('aria-invalid') === null,
    'attrs=' + JSON.stringify(words.attrs));

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS all input-label scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.labels = {}
        self.inputs = {}
        self.ids = set()
        self._label_for = None
        self._label_text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "label" and a.get("for"):
            self._label_for = a["for"]
            self._label_text = []
        if tag == "input" and a.get("id"):
            self.inputs[a["id"]] = a

    def handle_data(self, data):
        if self._label_for:
            self._label_text.append(data)

    def handle_endtag(self, tag):
        if tag == "label" and self._label_for:
            self.labels[self._label_for] = "".join(self._label_text).strip()
            self._label_for = None


def _page():
    page = _Page()
    page.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    return page


def test_inputs_have_real_labels_and_hints():
    page = _page()
    for input_id, hint_id, error_id in [
        ("numberInput", "numberHint", "numberError"),
        ("wordsInput", "wordsHint", "wordsError"),
    ]:
        assert page.labels.get(input_id), f"no <label for={input_id}> text"
        assert page.labels[input_id] != page.inputs[input_id].get("placeholder")
        assert hint_id in page.ids and error_id in page.ids
        describedby = page.inputs[input_id].get("aria-describedby", "").split()
        assert hint_id in describedby


def test_input_attributes():
    page = _page()
    assert page.inputs["numberInput"].get("inputmode") == "numeric"
    assert page.inputs["wordsInput"].get("spellcheck") == "false"
    assert page.inputs["wordsInput"].get("autocomplete") == "off"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_aria_invalid_lifecycle(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
