"""Demo result polish (issue #80).

Behavioural harness (Node vm + minimal DOM stub, following
test_app_empty_submit.py) checks the number->words render: the best
match must appear exactly once (excluded from the All chips) and the
All count must equal the number of All chips. Static checks cover the
empty-state CSS: before any submit the result boxes must be hidden
(no border/empty gap), and once they hold a result or the no-match
message they render normally (base border retained).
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
  vm.runInContext(appSrc + ';globalThis.__ready = dictionaryReady;', ctx);
  return { ctx, getEl };
}

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }
function occurrences(html, needle) { return html.split(needle).length - 1; }
// Visible-text occurrences (>TEXT<): the transfer button's data-value
// payload (#161) legitimately repeats the best value as an attribute;
// the #80 contract is that the best renders as content exactly once
// (a leaked All chip would still count here and fail).
function visibleOccurrences(html, needle) { return html.split('>' + needle + '<').length - 1; }
function chips(html) {
  // Nesting-aware extraction (#164 highlight spans inside chips):
  // walk span opens/closes from each chip opening, strip inner tags.
  const out = [];
  let i = 0;
  while (true) {
    const start = html.indexOf('<span class="chip"', i);
    if (start < 0) break;
    const openEnd = html.indexOf('>', start);
    let depth = 1;
    let j = openEnd + 1;
    while (j < html.length && depth > 0) {
      const nextOpen = html.indexOf('<span', j);
      const nextClose = html.indexOf('</span>', j);
      if (nextClose < 0) break;
      if (nextOpen !== -1 && nextOpen < nextClose) { depth++; j = nextOpen + 5; }
      else {
        depth--;
        if (depth === 0) { out.push(html.slice(openEnd + 1, nextClose).replace(/<[^>]+>/g, '')); j = nextClose + 7; break; }
        j = nextClose + 7;
      }
    }
    i = j;
  }
  return out;
}
function allCount(html) {
  const m = html.match(/All wordifications \((\d+)\)/);
  return m ? Number(m[1]) : null;
}

async function submit(getEl, formId, inputId, value) {
  getEl(inputId).value = value;
  const handler = getEl(formId).listeners['submit'][0];
  check(formId + ': submit handler registered', typeof handler === 'function', 'no submit listener');
  if (handler) await handler({ preventDefault() {} });
}

(async () => {
  const { ctx, getEl } = makeContext();
  await ctx.__ready;
  const numberResult = getEl('numberResult');
  const wordsResult = getEl('wordsResult');

  // Before first submit both result boxes are empty (CSS hides them).
  check('initial: numberResult empty', numberResult.innerHTML === '', JSON.stringify(numberResult.innerHTML));
  check('initial: wordsResult empty', wordsResult.innerHTML === '', JSON.stringify(wordsResult.innerHTML));

  // Default number: best match exactly once, excluded from All chips,
  // and the All count equals the number of chips rendered.
  await submit(getEl, 'numberForm', 'numberInput', '9878724665');
  let html = numberResult.innerHTML;
  const bestMatch = (html.match(/<div class="best-match">([^<]+)<\/div>/) || [])[1] || '';
  check('default: best match is 9878SCHOOL', bestMatch === '9878SCHOOL', html);
  check('default: best appears exactly once', visibleOccurrences(html, '9878SCHOOL') === 1, html);
  check('default: best excluded from All chips', !chips(html).includes('9878SCHOOL'), html);
  check('default: All count equals chip count',
    allCount(html) !== null && allCount(html) === chips(html).length,
    'count=' + allCount(html) + ' chips=' + JSON.stringify(chips(html)) + ' html=' + html);
  check('default: All chips are the non-best matches',
    JSON.stringify([...chips(html)].sort()) === JSON.stringify(['987TRAIN65', '98STRAIN65']),
    html);
  check('default: result non-empty (renders normally)', html !== '', html);

  // Only one match overall: best shown once, no All chips (and no
  // All count that disagrees with the chips).
  await submit(getEl, 'numberForm', 'numberInput', '5574992');
  html = numberResult.innerHTML;
  check('single: best appears exactly once', visibleOccurrences(html, '55PIZZA') === 1, html);
  check('single: no All chips', chips(html).length === 0, html);
  check('single: All count (if shown) equals chip count',
    allCount(html) === null || allCount(html) === chips(html).length,
    'count=' + allCount(html) + ' chips=' + JSON.stringify(chips(html)));

  // No-match flow unchanged: friendly message, non-empty result
  // (so the box renders), and no best-match/chip markup.
  await submit(getEl, 'numberForm', 'numberInput', '2222222');
  html = numberResult.innerHTML;
  check('no-match: message shown',
    html.includes('No wordification found'), html);
  check('no-match: result non-empty (renders normally)', html !== '', html);
  check('no-match: no best-match or chips',
    !html.includes('best-match') && chips(html).length === 0, html);

  // Words -> Number flow unchanged and renders a result.
  await submit(getEl, 'wordsForm', 'wordsInput', '55PIZZA');
  check('words: result shown', wordsResult.innerHTML.includes('5574992'), wordsResult.innerHTML);

  // Clearing via an empty submit empties the box again (#75 kept).
  await submit(getEl, 'numberForm', 'numberInput', '');
  check('empty-after-result: numberResult cleared', numberResult.innerHTML === '', JSON.stringify(numberResult.innerHTML));

  if (failures.length) {
    console.error('FAIL\n' + failures.join('\n'));
    process.exit(1);
  }
  console.log('PASS all demo-result-polish scenarios');
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_demo_result_polish_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_empty_result_boxes_hidden_by_css():
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    # Empty result boxes (before first submit / after clearing) are
    # hidden: no top border and no empty gap.
    assert re.search(r"\.demo-result:empty\s*\{[^}]*display\s*:\s*none", css), css
    # Non-empty results still render with the base top border.
    assert re.search(r"\.demo-result\s*\{[^}]*border-top\s*:", css), css


def test_result_boxes_start_empty_in_html():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    for result_id in ("numberResult", "wordsResult"):
        match = re.search(
            rf'id="{result_id}"[^>]*>([^<]*)</div>', html)
        assert match is not None, result_id
        assert match.group(1).strip() == "", (result_id, match.group(1))
        assert f'class="demo-result"' in html
