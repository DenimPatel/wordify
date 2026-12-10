"""Offline service worker behaviour (#171), Node vm harness + text pins."""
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

function makeResponse(url, body) {
  const resp = {
    ok: true, status: 200, url, _body: body,
    clone() { return resp; },
    async text() { return resp._body; },
  };
  return resp;
}
function normalizeKey(u) {
  const s = typeof u === 'string' ? u : u.url;
  try {
    const p = new URL(s, 'http://localhost/').pathname.replace(/^\//, '');
    return p === '' ? 'index.html' : p;
  } catch (_) { return s; }
}
function makeEnv() {
  const stores = new Map(); // cacheName -> Map(key -> response)
  const state = { offline: false, fetchCalls: [], listeners: {} };
  const fetchStub = async (input) => {
    const url = typeof input === 'string' ? input : input.url;
    state.fetchCalls.push(url);
    if (state.offline) throw new Error('offline');
    const body = url.includes('words.json') ? '["school"]' : ('body:' + url);
    return makeResponse(url, body);
  };
  const caches = {
    open: async (name) => {
      if (!stores.has(name)) stores.set(name, new Map());
      const store = stores.get(name);
      return {
        addAll: async (urls) => {
          for (const u of urls) {
            const resp = await fetchStub(u);
            store.set(normalizeKey(u), resp);
          }
        },
        put: async (key, resp) => { store.set(normalizeKey(key), resp); },
      };
    },
    match: async (req) => {
      const key = normalizeKey(req);
      for (const store of stores.values()) {
        if (store.has(key)) return store.get(key);
      }
      return undefined;
    },
    keys: async () => [...stores.keys()],
    delete: async (name) => stores.delete(name),
  };
  const selfObj = {
    addEventListener: (t, f) => { state.listeners[t] = f; },
    skipWaiting: async () => {},
    clients: { claim: async () => {} },
  };
  const ctx = { self: selfObj, caches, fetch: fetchStub, URL, console };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(repo, 'sw.js'), 'utf8'), ctx);
  return { ctx, state, stores };
}
function makeEvent(extra) {
  const ev = Object.assign({ waits: [], responded: null }, extra || {});
  ev.waitUntil = (p) => { ev.waits.push(Promise.resolve(p).catch(() => undefined)); };
  ev.respondWith = (p) => { ev.responded = Promise.resolve(p); };
  return ev;
}
async function settle(ev) {
  if (ev.responded) await ev.responded;
  await Promise.all(ev.waits);
  await new Promise(r => setTimeout(r, 5));
}

const failures = [];
function check(name, cond, detail) { if (!cond) failures.push(name + ' -- ' + detail); }

(async () => {
  const env = makeEnv();
  const { state, stores } = env;
  check('listeners registered', typeof state.listeners.install === 'function' && typeof state.listeners.fetch === 'function' && typeof state.listeners.activate === 'function',
    Object.keys(state.listeners).join(','));

  // Seed an old cache, then install + activate.
  stores.set('wordify-v0', new Map([['index.html', makeResponse('index.html', 'old')]]));
  let ev = makeEvent();
  state.listeners.install(ev);
  await settle(ev);
  const v1 = stores.get('wordify-v1');
  check('install precaches v1', !!v1, [...stores.keys()].join(','));
  check('precache includes dictionary + shell', !!v1 && v1.has('data/words.json') && v1.has('index.html') && v1.has('assets/js/app.js') && v1.has('assets/css/style.css'),
    v1 ? [...v1.keys()].join(',') : 'no v1');

  ev = makeEvent();
  state.listeners.activate(ev);
  await settle(ev);
  check('activate deletes old caches', !stores.has('wordify-v0') && stores.has('wordify-v1'), [...stores.keys()].join(','));

  // words.json online: network response, cached for offline.
  const wordsReq = () => ({ method: 'GET', mode: 'cors', url: 'http://localhost/data/words.json' });
  ev = makeEvent();
  state.listeners.fetch(Object.assign(ev, { request: wordsReq() }));
  let resp = await ev.responded;
  check('words online responds', resp && (await resp.text()) === '["school"]', String(resp && resp._body));

  // Offline: SWR serves cache for words + navigation fallback.
  state.offline = true;
  ev = makeEvent();
  state.listeners.fetch(Object.assign(ev, { request: wordsReq() }));
  resp = await ev.responded;
  check('words offline serves cached dictionary', resp && (await resp.text()) === '["school"]', String(resp && resp._body));
  await settle(ev);

  ev = makeEvent();
  state.listeners.fetch(Object.assign(ev, { request: { method: 'GET', mode: 'navigate', url: 'http://localhost/' } }));
  resp = await ev.responded;
  check('navigation offline falls back to cached page', !!resp && String(resp._body).length > 0, String(resp));

  // Static asset offline from cache.
  ev = makeEvent();
  state.listeners.fetch(Object.assign(ev, { request: { method: 'GET', mode: 'cors', url: 'http://localhost/assets/js/app.js' } }));
  resp = await ev.responded;
  check('static asset offline from cache', !!resp && String(resp._body).includes('app.js'), String(resp && resp._body));

  if (failures.length) { console.error('FAIL\n' + failures.join('\n')); process.exit(1); }
  console.log('PASS service-worker scenarios');
  process.exit(0);
})().catch((e) => { console.error('HARNESS ERROR', e); process.exit(2); });
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_service_worker_behaviour(tmp_path):
    script = tmp_path / "harness.js"
    script.write_text(HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_sw_registration_guards_file_protocol():
    js = (ROOT / "assets/js/app.js").read_text(encoding="utf-8")
    assert "navigator.serviceWorker.register('sw.js')" in js
    assert "!isFileProtocol" in js
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    assert "const CACHE_VERSION = 'wordify-v1';" in sw
    assert "'data/words.json'" in sw
    assert "stale-while-revalidate" in sw


FILE_HARNESS = r"""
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
let registrations = 0;
function boot(protocol) {
  const byId = new Map();
  const getEl = (id) => { if (!byId.has(id)) byId.set(id, new El(id)); return byId.get(id); };
  const ctx = {
    document: { getElementById: getEl, documentElement: new El('html'), addEventListener: () => {}, querySelectorAll: () => [], querySelector: () => null, createElement: () => new El('div') },
    window: { matchMedia: () => ({ matches: false }), location: { protocol } },
    navigator: { clipboard: { writeText: async () => {} }, serviceWorker: { register: async () => { registrations++; return {}; } } },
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
}
boot('file:');
if (registrations !== 0) { console.error('FAIL file:// registered SW x' + registrations); process.exit(1); }
boot('http:');
if (registrations !== 1) { console.error('FAIL http: registrations=' + registrations); process.exit(1); }
console.log('PASS file-protocol registration guard');
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_file_protocol_never_registers(tmp_path):
    script = tmp_path / "file_harness.js"
    script.write_text(FILE_HARNESS)
    result = subprocess.run(
        ["node", str(script), str(ROOT)], capture_output=True, text=True, timeout=60
    )
    assert result.returncode == 0, result.stdout + result.stderr
