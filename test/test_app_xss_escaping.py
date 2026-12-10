"""XSS regression checks for demo result rendering (assets/js/app.js).

No JS test runner exists in this repo, so this runs the real
trie.js + wordifier.js + app.js in Node's `vm` with a minimal DOM stub
following test_app_empty_submit.py (textContent setter escapes into
innerHTML, as a real DOM does). Covers issue #64: escapeHtml on every
innerHTML sink is load-bearing, verified directly on escapeHtml and
by the static sink audit below. Words->Number used to pass
punctuation through stringToNumber, so '55<svg onload=alert(1)>'
reached the sink and had to render as inert text; since #76 the demo
rejects characters outside letters/digits/space/'()'-'/'.' before
the sink, so those payloads now show an error and render nothing
(defence in depth — escapeHtml remains the backstop, not removed).
Number->Words best-match/all-results stay escaped with no visual
change to '9878SCHOOL'. Removing escapeHtml from any sink, or gutting
escapeHtml itself, still fails this test (verified by mutation).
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

function makeContext() {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const ctx = {
    document: {
      getElementById: getEl,
      addEventListener: () => {},
      querySelectorAll: () => [],
      querySelector: () => null,
      createElement: () => new El('div'),
    },
    window: { matchMedia: () => ({ matches: true }) },
    console: { error: () => {}, log: () => {}, warn: () => {} },
    fetch: async () => ({
      ok: true, status: 200,
      json: async () => ['school', 'train', 'strain', 'pizza'],
    }),
    setTimeout, clearTimeout,
    Event: class { constructor(type) { this.type = type; } },
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(trieSrc, ctx);
  vm.runInContext(wordifierSrc, ctx);
  vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady; globalThis.__escapeHtml = escapeHtml;', ctx);
  return { ctx, getEl };
}

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }

async function submit(getEl, formId, inputId, value) {
  getEl(inputId).value = value;
  const handler = getEl(formId).listeners['submit'][0];
  check(formId + ': submit handler registered', typeof handler === 'function', 'no submit listener');
  if (handler) await handler({ preventDefault() {} });
}

(async () => {
  const { ctx, getEl } = makeContext();
  await ctx.__ready;

  // escapeHtml itself: angle brackets and ampersand become entities,
  // plain alphanumeric (dictionary-derived) text is unchanged.
  check('escapeHtml: <svg payload escaped',
    ctx.__escapeHtml('<svg onload=alert(1)>') === '&lt;svg onload=alert(1)&gt;',
    JSON.stringify(ctx.__escapeHtml('<svg onload=alert(1)>')));
  check('escapeHtml: ampersand escaped',
    ctx.__escapeHtml('a&b<c>') === 'a&amp;b&lt;c&gt;',
    JSON.stringify(ctx.__escapeHtml('a&b<c>')));
  check('escapeHtml: alphanumeric unchanged',
    ctx.__escapeHtml('9878SCHOOL') === '9878SCHOOL',
    JSON.stringify(ctx.__escapeHtml('9878SCHOOL')));

  // Words -> Number payloads: '<', '=', '>' are outside the #76
  // allowed set, so the demo rejects them before the sink — no
  // element, no raw tag, no rendered result, error shown instead.
  // (The escaped-render path is still guarded by the direct
  // escapeHtml checks above and the static sink audit below.)
  await submit(getEl, 'wordsForm', 'wordsInput', '55<svg onload=alert(1)>');
  const svgHtml = getEl('wordsResult').innerHTML;
  const svgErr = getEl('wordsError');
  check('words svg payload: no <svg element', !svgHtml.includes('<svg'), svgHtml);
  check('words svg payload: no raw <784 tag', !svgHtml.includes('<784'), svgHtml);
  check('words svg payload: result cleared by #76 validation', svgHtml === '', svgHtml);
  check('words svg payload: error visible',
    svgErr.classList.contains('visible') && svgErr.textContent.trim() !== '',
    JSON.stringify(svgErr.textContent));

  // Second payload shape (<img onerror>) likewise rejected pre-sink.
  await submit(getEl, 'wordsForm', 'wordsInput', '55<img src=x onerror=alert(1)>');
  const imgHtml = getEl('wordsResult').innerHTML;
  const imgErr = getEl('wordsError');
  check('words img payload: no <img element', !imgHtml.includes('<img'), imgHtml);
  check('words img payload: no raw <464 tag', !imgHtml.includes('<464'), imgHtml);
  check('words img payload: result cleared by #76 validation', imgHtml === '', imgHtml);
  check('words img payload: error visible',
    imgErr.classList.contains('visible') && imgErr.textContent.trim() !== '',
    JSON.stringify(imgErr.textContent));

  // Number -> Words: best-match and all-results unchanged for a
  // normal number (escaped alphanumerics render identically).
  await submit(getEl, 'numberForm', 'numberInput', '9878724665');
  const numHtml = getEl('numberResult').innerHTML;
  check('number valid: best match 9878SCHOOL', numHtml.includes('9878SCHOOL'), numHtml);
  check('number valid: all-results chips present',
    numHtml.includes('98STRAIN65') && numHtml.includes('987TRAIN65'), numHtml);
  check('number valid: no escaped entities leaked', !numHtml.includes('&lt;') && !numHtml.includes('&amp;'), numHtml);

  if (failures.length) {
    console.error('FAIL\n' + failures.join('\n'));
    process.exit(1);
  }
  console.log('PASS all xss-escaping scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


def _static_sink_checks():
    """Every dynamic innerHTML interpolation must go through escapeHtml.

    Number->Words output is dictionary-derived (all alphanumeric), so
    dropping escapeHtml there is invisible dynamically — this audit is
    what makes removing it there fail, too (#64 criterion 2).
    """
    src = (ROOT / "assets/js/app.js").read_text(encoding="utf-8")
    failures = []
    for needle in ("escapeHtml(best)", "escapeHtml(d.w)",
                   "escapeHtml(digitsOnly)", "escapeHtml(displayNumber)",
                   "escapeHtml(telDigits)", "escapeHtml(candidate)",
                   "escapeHtml(preview.stripped)", "escapeHtml(preview.converted)",
                   "escapeHtml(value)", "escapeHtml(v)", "escapeHtml(e.v)", "escapeHtml(e.q)",
                   "escapeHtml(line)", "escapeHtml(msg)"):
        if needle not in src:
            failures.append("missing %s in app.js" % needle)
    for raw in ("${best}", "${w}", "${d.w}", "${number}", "${digitsOnly}", "${displayNumber}"):
        if raw in src:
            failures.append("unescaped %s interpolation in app.js" % raw)
    count = src.count("${escapeHtml(")
    # 12 template sinks: best (text + copy data/aria #129 + transfer
    # value #161 + compare pin #201 = 5); chip copy data/aria (#153)
    # + compare pin data/aria (#201) = 4; words copy data/aria over
    # digitsOnly (#166) + transfer value (#161) = 3. Chip highlighted
    # text (#164 slices) and compare-card text (#201) are additional
    # escapeHtml(...) concatenations pinned by needles above.
    if count != 12:
        failures.append("expected 12 escapeHtml( sink interpolations, found %d" % count)
    return failures


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_xss_escaping(tmp_path):
    failures = _static_sink_checks()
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
