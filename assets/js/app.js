// mobile menu
const menuBtn = document.getElementById('menuBtn');
const navLinks = document.getElementById('navLinks');
function setMenu(open) {
  navLinks.classList.toggle('open', open);
  menuBtn.setAttribute('aria-expanded', String(open));
}
menuBtn.addEventListener('click', () => setMenu(!navLinks.classList.contains('open')));
navLinks.querySelectorAll('a').forEach(a => a.addEventListener('click', () => setMenu(false)));
document.addEventListener('click', (e) => {
  if (!navLinks.classList.contains('open')) return;
  if (menuBtn.contains(e.target) || navLinks.contains(e.target)) return;
  setMenu(false);
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && navLinks.classList.contains('open')) {
    setMenu(false);
    menuBtn.focus();
  }
});
setMenu(false);

// footer year
document.getElementById('year').textContent = new Date().getFullYear();

// scroll reveal
const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const revealEls = document.querySelectorAll('.reveal');
if (prefersReduced) {
  revealEls.forEach(el => el.classList.add('is-visible'));
} else if ('IntersectionObserver' in window) {
  const io = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        io.unobserve(entry.target);
      }
    });
  }, { threshold: 0.12 });
  revealEls.forEach(el => io.observe(el));
} else {
  revealEls.forEach(el => el.classList.add('is-visible'));
}

// demo tabs: APG tablist with automatic activation (#118). Arrow/Home/End
// move focus and show the panel (same as click); roving tabindex keeps
// the tab interface a single Tab stop, on the selected tab.
const demoTabs = [...document.querySelectorAll('.demo-tab')];
function activateDemoTab(tab) {
  demoTabs.forEach(t => {
    const selected = t === tab;
    t.classList.toggle('active', selected);
    t.setAttribute('aria-selected', String(selected));
    t.setAttribute('tabindex', selected ? '0' : '-1');
    const panel = document.getElementById(t.dataset.target);
    if (!panel) return;
    panel.classList.toggle('active', selected);
    panel.hidden = !selected;
    if (selected) { if (panel.removeAttribute) panel.removeAttribute('hidden'); }
    else if (panel.setAttribute) panel.setAttribute('hidden', '');
  });
  // Share-state sync (#157): mode follows the active tab. Guarded
  // because the initial activation runs before shareState exists.
  try {
    shareState.mode = tab.dataset.target === 'panel-words' ? 'words' : 'number';
    updateShareUrl();
  } catch (_) { /* shareState not yet initialized on first activation */ }
}
demoTabs.forEach((tab, index) => {
  tab.addEventListener('click', () => activateDemoTab(tab));
  tab.addEventListener('keydown', (e) => {
    let nextIndex = null;
    if (e.key === 'ArrowRight') nextIndex = (index + 1) % demoTabs.length;
    else if (e.key === 'ArrowLeft') nextIndex = (index - 1 + demoTabs.length) % demoTabs.length;
    else if (e.key === 'Home') nextIndex = 0;
    else if (e.key === 'End') nextIndex = demoTabs.length - 1;
    if (nextIndex === null) return;
    e.preventDefault();
    activateDemoTab(demoTabs[nextIndex]);
    demoTabs[nextIndex].focus();
  });
});
const initialDemoTab = demoTabs.find(t => t.classList.contains('active')) || demoTabs[0];
if (initialDemoTab) activateDemoTab(initialDemoTab);

// wordifier setup
let wordifier = null;
let dictionaryTrie = null;
// Over file://, fetch('data/words.json') always fails (CORS) and refreshing
// can never help (#78): skip the fetch and tell the user to serve over http.
const isFileProtocol = !!(window.location && window.location.protocol === 'file:');
// Offline support (#171): register the root-scope service worker
// (sw.js at the site root) on HTTP(S) loads only. file:// already
// shows serve-over-HTTP guidance above and must never register.
// Registration failure is non-fatal: the demo works online-only.
if (!isFileProtocol && typeof navigator !== 'undefined' && 'serviceWorker' in navigator) {
  try {
    const registration = navigator.serviceWorker.register('sw.js');
    if (registration && typeof registration.catch === 'function') {
      registration.catch(() => { /* offline support is best-effort */ });
    }
  } catch (_) { /* offline support is best-effort */ }
}
const DICTIONARY_LOAD_ERROR = isFileProtocol
  ? "Dictionary failed to load. This demo cannot load its dictionary from file:// — serve this folder over HTTP instead, e.g. run 'python3 -m http.server 8000' in this folder and open http://localhost:8000/."
  : 'Dictionary failed to load. Please refresh and try again.';
const NUMBER_INPUT_ERROR = 'Please enter a valid phone number using digits only (0 or 1 are not allowed after the first two digits).';
// Deferred so showError/ERROR_INPUTS below are initialized when it runs.
// Extracted as loadDictionary() (#159) so the Number panel can retry a
// failed fetch in place instead of requiring a page reload; the retry
// button stays hidden under file://, where re-fetching can never help.
function showDictionaryRetry() {
  const btn = document.getElementById('dictionaryRetry');
  if (btn && !isFileProtocol) btn.hidden = false;
}
function hideDictionaryRetry() {
  const btn = document.getElementById('dictionaryRetry');
  if (btn) btn.hidden = true;
}
function loadDictionary() {
  // #151 (supersedes #77 for the Words panel only): dictionary-load
  // errors surface on the Number panel only. Words->Number is static
  // (#138) and needs no dictionary, so #wordsError must not carry a
  // dictionary-load message (or aria-invalid) at load.
  if (isFileProtocol) {
    return Promise.resolve().then(() => {
      showError(document.getElementById('numberError'), DICTIONARY_LOAD_ERROR);
    });
  }
  return fetch('data/words.json')
    .then(res => {
      if (!res.ok) {
        throw new Error('Failed to load dictionary: HTTP ' + res.status);
      }
      return res.json();
    })
    .then(words => {
      if (!Array.isArray(words) || words.length === 0 ||
          !words.every(word => typeof word === 'string' && /^[a-z]+$/.test(word))) {
        throw new Error('Failed to load dictionary: unexpected payload');
      }
      const trie = new Trie();
      words.forEach(word => trie.insert(word));
      wordifier = new Wordifier(trie);
      dictionaryTrie = trie;
      // Loaded-count trust signal (#194): derived from the payload
      // (unique words), never hard-coded, so it cannot drift.
      const dictionaryStatus = document.getElementById('dictionaryStatus');
      if (dictionaryStatus) {
        const uniqueCount = new Set(words).size;
        dictionaryStatus.textContent = 'Built-in dictionary: ' + uniqueCount +
          ' unique word' + (uniqueCount === 1 ? '' : 's') + ' loaded.';
      }
      hideDictionaryRetry();
      const numberErrorEl = document.getElementById('numberError');
      if (numberErrorEl && numberErrorEl.textContent === DICTIONARY_LOAD_ERROR) {
        clearError(numberErrorEl);
      }
    })
    .catch(err => {
      console.error('Failed to load dictionary', err);
      showError(document.getElementById('numberError'), DICTIONARY_LOAD_ERROR);
      showDictionaryRetry();
    });
}
let dictionaryReady = loadDictionary();
const dictionaryRetryBtn = document.getElementById('dictionaryRetry');
if (dictionaryRetryBtn) {
  dictionaryRetryBtn.addEventListener('click', () => {
    wordifier = null;
    dictionaryTrie = null;
    dictionaryReady = loadDictionary();
  });
}

// Each error element belongs to one input; showing an error marks that
// input aria-invalid and links hint + error via aria-describedby (#84).
const ERROR_INPUTS = {
  numberError: ['numberInput', 'numberHint'],
  wordsError: ['wordsInput', 'wordsHint'],
};

function showError(errorEl, message) {
  errorEl.textContent = message;
  errorEl.classList.add('visible');
  const pair = ERROR_INPUTS[errorEl.id];
  if (pair) {
    const input = document.getElementById(pair[0]);
    if (input) {
      input.setAttribute('aria-invalid', 'true');
      input.setAttribute('aria-describedby', pair[1] + ' ' + errorEl.id);
    }
  }
}

function clearError(errorEl) {
  errorEl.classList.remove('visible');
  errorEl.textContent = '';
  const pair = ERROR_INPUTS[errorEl.id];
  if (pair) {
    const input = document.getElementById(pair[0]);
    if (input) {
      if (typeof input.removeAttribute === 'function') {
        input.removeAttribute('aria-invalid');
      } else if (input.attrs) {
        delete input.attrs['aria-invalid'];
      }
      input.setAttribute('aria-describedby', pair[1]);
    }
  }
}

// Number -> Words
const numberForm = document.getElementById('numberForm');
const numberInput = document.getElementById('numberInput');
const numberResult = document.getElementById('numberResult');
const numberError = document.getElementById('numberError');

// Live cleaned-length counter + first invalid 0/1 position (#158).
// Computed from the cleaned value only (same cleaning as submit);
// display-only feedback — library validation rules are unchanged.
const numberCounter = document.getElementById('numberCounter');
const numberPositionHint = document.getElementById('numberPositionHint');
const numberPreview = document.getElementById('numberPreview');
function cleanedNumberValue() {
  try {
    return removeNonAlphaNumeric(numberInput.value);
  } catch (_) {
    return '';
  }
}
function updateNumberCounter() {
  if (!numberCounter) return;
  const cleaned = cleanedNumberValue();
  numberCounter.textContent = cleaned.length + ' / ' + MAX_NUMBER_LENGTH + ' characters';
  numberCounter.classList.toggle('over', cleaned.length > MAX_NUMBER_LENGTH);
  if (numberPositionHint) {
    let msg = '';
    if (/^[0-9]+$/.test(cleaned)) {
      for (let i = 2; i < cleaned.length; i++) {
        if (cleaned[i] === '0' || cleaned[i] === '1') {
          msg = "'" + cleaned[i] + "' at cleaned position " + (i + 1) +
            ' is not allowed after the first two digits.';
          break;
        }
      }
    }
    numberPositionHint.textContent = msg;
  }
  // Prefix preview (#160): first two cleaned characters are kept,
  // the rest is wordified. Built from the cleaned value only and
  // escaped, since cleaned text may contain non-digit characters.
  if (numberPreview) {
    if (!cleaned) {
      numberPreview.innerHTML = '';
    } else {
      const kept = cleaned.slice(0, 2);
      const rest = cleaned.slice(2);
      numberPreview.innerHTML =
        '<span class="preview-kept">' + escapeHtml(kept) + '</span>' +
        '<span class="preview-label">kept</span>' +
        (rest
          ? '<span class="preview-wordified">' + escapeHtml(rest) + '</span>' +
            '<span class="preview-label">wordified</span>'
          : '');
    }
  }
}
numberInput.addEventListener('input', updateNumberCounter);
updateNumberCounter();

// Busy state (#155): while awaiting the dictionary or searching,
// the submit button disables with visible status text and the result
// region carries aria-busy. Cleared on every exit path of the Number
// handler below (success, empty, no-match, error, dictionary failure).
const numberSubmitBtn = document.getElementById('numberSubmit');
function setNumberBusy(busy, label) {
  if (numberSubmitBtn) {
    numberSubmitBtn.disabled = busy;
    numberSubmitBtn.textContent = busy ? label : 'Wordify';
  }
  if (busy) {
    numberResult.setAttribute('aria-busy', 'true');
  } else if (typeof numberResult.removeAttribute === 'function') {
    numberResult.removeAttribute('aria-busy');
  } else if (numberResult.attrs) {
    delete numberResult.attrs['aria-busy'];
  }
}
function clearNumberBusy() { setNumberBusy(false); }

// After an explicit submit, land focus on the result region (#169) so
// keyboard/screen-reader users meet the answer instead of hunting for
// it. Submit-only by design: live-typing paths must never call this.
function focusResultRegion(resultEl) {
  if (resultEl && typeof resultEl.focus === 'function') resultEl.focus();
}

// Derive the best match from the single allWordifications() pass
// (#156), mirroring Wordifier.numberToWords exactly: the longest
// matched word wins and a later candidate wins ties (>=). The matched
// word is the letter run in each result (digit prefix + word +
// digit suffix), so no second exhaustive search is needed.
function bestWordificationFromAll(all) {
  let result = '';
  let lastWord = '';
  for (const ans of all) {
    const m = /^[0-9]+([A-Za-z]+)/.exec(ans);
    const word = m ? m[1] : '';
    if (word.length >= lastWord.length) {
      result = ans;
      lastWord = word;
    }
  }
  return result;
}

// Paginated All-results rendering (#200): the full match list is kept
// in memory but only the first page paints, so many-match numbers do
// not jank low-end phones with hundreds of chips. Count label and
// screen-reader summary always report the full total.
const RESULTS_PAGE_SIZE = 20;
let lastNumberSearch = null;
let shownOthersCount = 0;
let allFilterText = '';
function renderNumberResults(focusAfter) {
  if (!lastNumberSearch) return;
  const best = lastNumberSearch.best;
  const others = lastNumberSearch.others;
  let html = '<span class="visually-hidden">' + lastNumberSearch.total + ' ' +
    (lastNumberSearch.total === 1 ? 'wordification' : 'wordifications') + ' found.</span>';
  if (best) {
    const isFavorite = loadStoredList(FAVORITES_KEY).includes(lastNumberSearch.query);
    html += `<div class="best-match-label">Best match</div><div class="best-match">${escapeHtml(best)}</div><button type="button" class="copy-btn" data-copy="${escapeHtml(best)}" aria-label="Copy ${escapeHtml(best)}">Copy</button><button type="button" class="copy-btn transfer-btn" data-transfer-target="panel-words" data-value="${escapeHtml(best)}">Convert this</button><button type="button" class="copy-btn favorite-btn" id="favoriteToggle" data-favorite-toggle="1" aria-pressed="${isFavorite ? 'true' : 'false'}">${isFavorite ? '★ Favorited' : '☆ Favorite'}</button><button type="button" class="copy-btn compare-pin-btn" data-compare-pin="${escapeHtml(best)}">Pin to compare</button>`;
  }
  if (others.length > 0) {
    // Display sorting (#164): presentation only — matched-word length
    // descending, generation order as tiebreak; the best match above
    // and copy/export payloads keep computation order. Filter (#164)
    // narrows by substring before paging; label keeps the full total.
    const decorated = others.map((w, idx) => {
      const m = /[A-Za-z]+/.exec(w);
      return { w, idx, len: m ? m[0].length : 0, start: m ? m.index : 0, run: m ? m[0] : '' };
    });
    const filtered = allFilterText
      ? decorated.filter(d => d.w.toLowerCase().includes(allFilterText))
      : decorated;
    const sorted = filtered.slice().sort((a, b) => (b.len - a.len) || (a.idx - b.idx));
    const labelSuffix = allFilterText ? ' · ' + filtered.length + ' matching' : '';
    html += `<div class="best-match-label" style="margin-top:24px;">All wordifications (${others.length})${labelSuffix}</div>`;
    const visible = sorted.slice(0, shownOthersCount);
    html += `<div class="all-results">${visible.map(d => {
      const highlighted = escapeHtml(d.w.slice(0, d.start)) +
        '<span class="match-highlight">' + escapeHtml(d.run) + '</span>' +
        escapeHtml(d.w.slice(d.start + d.run.length));
      return `<span class="chip">${highlighted}</span><span class="match-len">(${d.len})</span><button type="button" class="copy-btn" data-copy="${escapeHtml(d.w)}" aria-label="Copy ${escapeHtml(d.w)}">Copy</button><button type="button" class="copy-btn compare-pin-btn" data-compare-pin="${escapeHtml(d.w)}" aria-label="Pin ${escapeHtml(d.w)} to compare">Pin</button>`;
    }).join('')}</div>`;
    const remaining = sorted.length - visible.length;
    if (remaining > 0) {
      html += '<button type="button" class="copy-btn show-more-btn" id="showMoreResults" data-show-more="1">Show more (' + remaining + ' more)</button>';
    }
  }
  const allFilterRow = document.getElementById('allFilterRow');
  if (allFilterRow) allFilterRow.hidden = !(others.length > 8);
  if (best || others.length > 0) {
    html += '<div class="export-row">' +
      '<button type="button" class="copy-btn" data-export="copy-all">Copy all</button>' +
      '<button type="button" class="copy-btn" data-export="download">Download .txt</button>' +
      '<button type="button" class="copy-btn" data-export="share">Share</button></div>';
  }
  numberResult.innerHTML = html;
  if (focusAfter) focusResultRegion(numberResult);
}

// Live All-matches filter (#164): the input lives outside the
// re-rendered result region, so typing never loses focus; filtering
// resets paging to the first page of matches.
const allFilterInput = document.getElementById('allFilterInput');
if (allFilterInput) {
  allFilterInput.addEventListener('input', () => {
    allFilterText = String(allFilterInput.value || '').trim().toLowerCase();
    shownOthersCount = RESULTS_PAGE_SIZE;
    renderNumberResults(false);
  });
}

let numberSearchSeq = 0;
async function runNumberSearch(options) {
  const focusAfter = !!(options && options.focusAfter);
  const live = !!(options && options.live);
  const seq = ++numberSearchSeq;
  clearError(numberError);
  lastNumberSearch = null;
  updateNumberCounter();
  const value = numberInput.value.trim();
  // Demo-level fast reject (#101): a cleaned length over the shared
  // MAX_NUMBER_LENGTH (wordifier.js, mirrors Python #73) errors here,
  // before waiting on the dictionary fetch or any combination work, so
  // a long paste never leaves the page unresponsive. The library guard
  // remains the backstop; cleaned length governs, so punctuation on
  // valid numbers (e.g. '(987) 872-4665', raw 14 / cleaned 10) passes.
  let cleaned = '';
  try {
    cleaned = removeNonAlphaNumeric(value);
  } catch (_) {
    // Unexpected (e.g. non-string): leave cleaned empty so the
    // Wordifier path below reports its digits-only error instead of
    // a misleading length one. Non-ASCII punctuation/whitespace is
    // stripped by the cleaner (#139), not rejected here.
  }
  if (cleaned.length > MAX_NUMBER_LENGTH) {
    shareState.q = ''; updateShareUrl();
    numberResult.innerHTML = '';
    showError(numberError, 'Number must clean to at most ' + MAX_NUMBER_LENGTH + ' characters to wordify.');
    return;
  }
  setNumberBusy(true, 'Loading dictionary…');
  try {
    await dictionaryReady;
    if (seq !== numberSearchSeq) return; // stale live result (#154)
    if (!wordifier) {
      showError(numberError, DICTIONARY_LOAD_ERROR);
      return;
    }
    if (!value) {
      numberResult.innerHTML = '';
      if (!live) {
        shareState.q = ''; updateShareUrl();
        showError(numberError, 'Please enter a phone number.');
      }
      return;
    }
  try {
    const all = wordifier.allWordifications(value);
    const best = bestWordificationFromAll(all);
    const unique = [...new Set(all)];
    if (!best && unique.length === 0) {
      // Actionable recovery (#165): offer the last 7 digits as a new
      // candidate (never auto-submitted); if that suffix itself breaks
      // the 0/1 rule, say so instead of offering a doomed retry.
      const candidate = cleaned.length > 7 ? cleaned.slice(-7) : '';
      const candidateValid = candidate.length === 7 && !/[01]/.test(candidate.slice(2));
      let recovery = '';
      if (candidate && candidateValid) {
        recovery = ' <button type="button" class="copy-btn recovery-btn" data-retry-value="' + escapeHtml(candidate) + '">Try last 7 digits (' + escapeHtml(candidate) + ')</button>';
      } else if (candidate) {
        recovery = ' <span class="demo-result-hint">Its last 7 digits also contain 0 or 1 after the first two digits — try a shorter number or change digits after the first two.</span>';
      }
      numberResult.innerHTML = '<span class="visually-hidden">No wordifications found.</span><p class="demo-result-empty">No wordification found for this number — all starting positions were checked. Try another one.' + recovery + '</p>';
      shareState.q = value; updateShareUrl();
      recordRecent(RECENTS_NUMBER_KEY, value);
      if (focusAfter) focusResultRegion(numberResult);
      return;
    }
    // Best match is shown once above (#80): exclude it from All.
    const others = best ? unique.filter(w => w !== best) : unique;
    lastNumberSearch = { query: value, best: best || '', others, total: unique.length };
    shownOthersCount = Math.min(RESULTS_PAGE_SIZE, others.length);
    allFilterText = '';
    const allFilterInputEl = document.getElementById('allFilterInput');
    if (allFilterInputEl) allFilterInputEl.value = '';
    shareState.q = value; updateShareUrl();
    recordRecent(RECENTS_NUMBER_KEY, value);
    renderNumberResults(focusAfter);
  } catch (err) {
    shareState.q = ''; updateShareUrl();
    if (err instanceof WordifierError) {
      showError(numberError, err.message || NUMBER_INPUT_ERROR);
    } else {
      console.error(err);
      showError(numberError, NUMBER_INPUT_ERROR);
    }
    numberResult.innerHTML = '';
  }
  } finally {
    if (seq === numberSearchSeq) clearNumberBusy();
  }
}

numberForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  await runNumberSearch({ focusAfter: true, live: false });
});

// Live conversion while typing (#154): debounced Number searches
// (the >13 fast-reject inside runNumberSearch still runs before any
// dictionary wait). Live runs never steal focus (#169) and stale
// results are dropped via the sequence guard in runNumberSearch.
let numberLiveTimer = null;
numberInput.addEventListener('input', () => {
  if (numberLiveTimer) clearTimeout(numberLiveTimer);
  numberLiveTimer = setTimeout(() => {
    runNumberSearch({ focusAfter: false, live: true });
  }, 300);
});

// Words -> Number
const wordsForm = document.getElementById('wordsForm');
const wordsInput = document.getElementById('wordsInput');
const wordsResult = document.getElementById('wordsResult');
const wordsError = document.getElementById('wordsError');

// Demo-only ASCII preview (#175): NFD-strip diacritics so an accented
// entry like 'café' can be retried as 'cafe'. Library behaviour is
// unchanged — stringToNumber still rejects the accented input with
// the same WordifierError (parity fixtures cover that); characters
// with no decomposition (ø, æ) simply yield no preview.
function asciiPreviewFor(value) {
  if (typeof value.normalize !== 'function') return null;
  const stripped = value.normalize('NFD').replace(/[̀-ͯ]/g, '');
  if (stripped === value || !/[A-Za-z]/.test(stripped)) return null;
  try {
    return { stripped, converted: Wordifier.wordsToNumber(stripped) };
  } catch (_) {
    return null;
  }
}

async function runWordsConversion(options) {
  const focusAfter = !!(options && options.focusAfter);
  const live = !!(options && options.live);
  try {
    clearError(wordsError);
    // Demo-level validation (#76) runs first, and there is no
    // dictionary wait after it (#138): words->number is a static
    // conversion (Wordifier.wordsToNumber needs no Trie), so a
    // failed/slow/file:// dictionary load must not stall or block
    // it. The Number panel above keeps its dictionaryReady gate
    // (#77/#78); only this words path is ungated. Invalid input
    // must still fail fast with a visible error (mirrors the
    // number panel's #101 fast reject) instead of rendering
    // confident nonsense such as '123' -> 'Phone number 123'.
    // Coerce the raw value defensively so an odd value can never
    // throw out of the handler on .trim() (#76 criterion 2).
    const rawValue = wordsInput.value;
    const value = (typeof rawValue === 'string' ? rawValue : String(rawValue ?? '')).trim();
    if (!value) {
      wordsResult.innerHTML = '';
      if (!live) {
        shareState.w = ''; updateShareUrl();
        showError(wordsError, 'Please enter a word or number.');
      }
      return;
    }
    // Characters outside letters/digits/space/'()'-'/'.' are rejected
    // here. Non-ASCII letters (café, É, naïve) are treated as letters
    // by this check and fall through to wordsToNumber below, whose
    // #69 Unsupported-character error is shown unchanged — the demo
    // does not duplicate that library rejection.
    if (/[^\p{L}0-9\s().-]+/u.test(value)) {
      shareState.w = ''; updateShareUrl();
      wordsResult.innerHTML = '';
      showError(wordsError, "Please enter a word using only letters, digits, spaces and ()-. punctuation, with at least one letter.");
      return;
    }
    // No ASCII letter: digits/symbols-only input ('123', '---',
    // '(123)') has nothing to convert. Inputs whose only letters are
    // non-ASCII skip this and let the library reject them (#69).
    if (!/[A-Za-z]/.test(value) && !/[^\x00-\x7F]/.test(value)) {
      shareState.w = ''; updateShareUrl();
      wordsResult.innerHTML = '';
      showError(wordsError, 'Please enter a word containing at least one letter — numbers or punctuation alone cannot be converted.');
      return;
    }
    // #138: no `await dictionaryReady` / `!wordifier` gate here —
    // wordsToNumber is static and needs only the character mapping.
    try {
      const number = Wordifier.wordsToNumber(value);
      // Tap-to-call + readable grouping (#166): href and copy payload
      // use digits only (leading + preserved when present); display
      // groups 10-digit results as (AAA) BBB-CCCC. The vanity form in
      // the Number panel stays plain text — never a tel: href.
      const digitsOnly = number.replace(/[^0-9]/g, '');
      const telDigits = (value.trim().charAt(0) === '+' ? '+' : '') + digitsOnly;
      let displayNumber = number;
      if (digitsOnly.length === 10) {
        displayNumber = '(' + digitsOnly.slice(0, 3) + ') ' + digitsOnly.slice(3, 6) + '-' + digitsOnly.slice(6);
      } else if (digitsOnly.length === 11 && digitsOnly.charAt(0) === '1') {
        displayNumber = '+1 (' + digitsOnly.slice(1, 4) + ') ' + digitsOnly.slice(4, 7) + '-' + digitsOnly.slice(7);
      }
      const numberHtml = digitsOnly.length >= 3
        ? '<a class="result-number" href="tel:' + escapeHtml(telDigits) + '" aria-label="Call ' + escapeHtml(displayNumber) + '">' + escapeHtml(displayNumber) + '</a>'
        : '<div class="result-number">' + escapeHtml(displayNumber) + '</div>';
      wordsResult.innerHTML = '<span class="visually-hidden">Converted to ' + escapeHtml(digitsOnly) + '.</span>' + `<div class="best-match-label">Phone number</div>${numberHtml}<button type="button" class="copy-btn" data-copy="${escapeHtml(digitsOnly)}" aria-label="Copy ${escapeHtml(digitsOnly)}">Copy</button><button type="button" class="copy-btn transfer-btn" data-transfer-target="panel-number" data-value="${escapeHtml(digitsOnly)}">Wordify this</button>`;
      if (focusAfter) focusResultRegion(wordsResult);
      shareState.w = value; updateShareUrl();
      recordRecent(RECENTS_WORDS_KEY, value);
    } catch (err) {
      // #69: non-ASCII letters now raise from wordsToNumber; show the
      // friendly WordifierError message instead of an uncaught throw.
      // #175: offer a one-click ASCII preview chip when stripping
      // diacritics yields a supported spelling.
      let previewHtml = '';
      shareState.w = ''; updateShareUrl();
      if (err instanceof WordifierError) {
        showError(wordsError, err.message || 'Please enter a word or number.');
        const preview = asciiPreviewFor(value);
        if (preview) {
          previewHtml = '<button type="button" class="copy-btn ascii-preview-btn" data-ascii-value="' + escapeHtml(preview.stripped) + '">Try ' + escapeHtml(preview.stripped) + ' → ' + escapeHtml(preview.converted) + '</button>';
        }
      } else {
        console.error(err);
        showError(wordsError, 'Please enter a word or number.');
      }
      wordsResult.innerHTML = previewHtml;
    }
  } catch (err) {
    // Backstop (#76 criterion 2): nothing in this handler — value
    // access or error rendering — may escape as an uncaught
    // exception; show the friendly error instead.
    console.error(err);
    try {
      showError(wordsError, 'Please enter a word or number.');
    } catch (_) {
      // Error element itself unavailable; nothing safe left to render.
    }
    wordsResult.innerHTML = '';
  }
}

wordsForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  await runWordsConversion({ focusAfter: true, live: false });
});

// Live conversion while typing (#154): debounced, and still ungated
// by the dictionary (#138 — wordsToNumber is static). Live runs
// never steal focus (#169).
let wordsLiveTimer = null;
wordsInput.addEventListener('input', () => {
  if (wordsLiveTimer) clearTimeout(wordsLiveTimer);
  wordsLiveTimer = setTimeout(() => {
    runWordsConversion({ focusAfter: false, live: true });
  }, 300);
});

// Shareable demo state (#129 ?n=, generalized by #157 to
// ?mode=&q=&w=): successful conversions write their trimmed value;
// validation errors REMOVE that panel's param (pinned decision: the
// URL must never encode an invalid value as if shareable). Legacy
// ?n= is still accepted on load (as q). Values are data only — they
// land in input.value / validation paths, never innerHTML. Hash and
// the inactive panel's param are preserved across updates.
const shareState = { mode: 'number', q: '', w: '' };
function buildShareUrl() {
  try {
    if (typeof URLSearchParams === 'undefined') return null;
    const params = new URLSearchParams();
    params.set('mode', shareState.mode);
    if (shareState.q) params.set('q', shareState.q);
    if (shareState.w) params.set('w', shareState.w);
    const path = (window.location && window.location.pathname) || '/';
    const hash = (window.location && window.location.hash) || '';
    return path + '?' + params.toString() + hash;
  } catch (_) {
    return null;
  }
}
function updateShareUrl() {
  try {
    if (typeof history === 'undefined' || !history.replaceState) return;
    const url = buildShareUrl();
    if (url) history.replaceState(null, '', url);
  } catch (_) { /* share/bootstrapping is best-effort */ }
}
function restoreShareState() {
  try {
    if (typeof URLSearchParams === 'undefined') return;
    const search = (window.location && window.location.search) || '';
    const params = new URLSearchParams(search);
    shareState.mode = params.get('mode') === 'words' ? 'words' : 'number';
    shareState.q = params.get('q') || params.get('n') || '';
    shareState.w = params.get('w') || '';
    if (shareState.q) numberInput.value = shareState.q;
    if (shareState.w) wordsInput.value = shareState.w;
    updateNumberCounter();
    const target = shareState.mode === 'words' ? 'panel-words' : 'panel-number';
    const tab = demoTabs.find(t => t.dataset && t.dataset.target === target);
    if (tab) activateDemoTab(tab);
    if (shareState.mode === 'words' && shareState.w) {
      runWordsConversion({ focusAfter: false, live: false });
    } else if (shareState.q) {
      runNumberSearch({ focusAfter: false, live: false });
    }
  } catch (_) { /* malformed params fall back to defaults */ }
}

// Recent searches on-device (#162): last 10 submitted queries per
// panel, stored only in localStorage — nothing leaves the device.
// Storage failures (private mode, quota, no localStorage) degrade
// silently to no-history; rendering always uses escapeHtml.
const RECENTS_NUMBER_KEY = 'wordify.recents.number.v1';
const RECENTS_WORDS_KEY = 'wordify.recents.words.v1';
function loadStoredList(key) {
  try {
    if (typeof localStorage === 'undefined') return [];
    const raw = localStorage.getItem(key);
    const parsed = raw ? JSON.parse(raw) : null;
    return Array.isArray(parsed) ? parsed.filter(v => typeof v === 'string') : [];
  } catch (_) {
    return [];
  }
}
function saveStoredList(key, list) {
  try {
    if (typeof localStorage === 'undefined') return false;
    localStorage.setItem(key, JSON.stringify(list));
    return true;
  } catch (_) {
    return false;
  }
}
function recordRecent(key, value) {
  if (!value) return;
  const list = loadStoredList(key).filter(v => v !== value);
  list.unshift(value);
  saveStoredList(key, list.slice(0, 10));
  renderRecents();
}
function recentChipHtml(panel, value) {
  return '<button type="button" class="example-chip recent-chip" data-recent-run="' + escapeHtml(value) + '">' + escapeHtml(value) + '</button>' +
    '<button type="button" class="recent-remove" data-recent-remove="' + escapeHtml(value) + '" aria-label="Remove ' + escapeHtml(value) + ' from recent searches">×</button>';
}
function renderRecentList(panel, key, listId, blockId) {
  const listEl = document.getElementById(listId);
  const block = document.getElementById(blockId);
  if (!listEl) return;
  const list = loadStoredList(key);
  listEl.innerHTML = list.map(v => recentChipHtml(panel, v)).join('');
  if (block) block.hidden = list.length === 0;
}
function renderRecents() {
  renderRecentList('number', RECENTS_NUMBER_KEY, 'numberRecents', 'numberRecentsBlock');
  renderRecentList('words', RECENTS_WORDS_KEY, 'wordsRecents', 'wordsRecentsBlock');
}
function storedListButton(target, datasetKey, selector) {
  if (target.dataset && typeof target.dataset[datasetKey] === 'string') return target;
  if (typeof target.closest === 'function') return target.closest(selector);
  return null;
}
function wireRecentList(listId, key, inputEl, formEl) {
  const listEl = document.getElementById(listId);
  if (!listEl) return;
  listEl.addEventListener('click', (e) => {
    const target = e && e.target;
    if (!target) return;
    const runBtn = storedListButton(target, 'recentRun', '[data-recent-run]');
    if (runBtn) {
      runDemoValue(inputEl, formEl, runBtn.dataset.recentRun);
      return;
    }
    const removeBtn = storedListButton(target, 'recentRemove', '[data-recent-remove]');
    if (removeBtn) {
      saveStoredList(key, loadStoredList(key).filter(v => v !== removeBtn.dataset.recentRemove));
      renderRecents();
    }
  });
}
function wireClearHistory(buttonId, key) {
  const btn = document.getElementById(buttonId);
  if (!btn) return;
  btn.addEventListener('click', () => {
    saveStoredList(key, []);
    renderRecents();
    announceCopyStatus('Recent searches cleared.');
  });
}
wireRecentList('numberRecents', RECENTS_NUMBER_KEY, numberInput, numberForm);
wireRecentList('wordsRecents', RECENTS_WORDS_KEY, wordsInput, wordsForm);
wireClearHistory('numberRecentsClear', RECENTS_NUMBER_KEY);
wireClearHistory('wordsRecentsClear', RECENTS_WORDS_KEY);
renderRecents();

// Favorites (#163, builds on recents storage): starred best matches
// persist separately from recents — clearing recents never touches
// favorites. Toggle lives beside the best match; the list re-runs
// the pinned number on activation.
const FAVORITES_KEY = 'wordify.favorites.number.v1';
function renderFavorites() {
  const listEl = document.getElementById('numberFavorites');
  const block = document.getElementById('numberFavoritesBlock');
  if (!listEl) return;
  const favorites = loadStoredList(FAVORITES_KEY);
  listEl.innerHTML = favorites.map(v =>
    '<button type="button" class="example-chip recent-chip" data-favorite-run="' + escapeHtml(v) + '">' + escapeHtml(v) + '</button>' +
    '<button type="button" class="recent-remove" data-favorite-remove="' + escapeHtml(v) + '" aria-label="Remove ' + escapeHtml(v) + ' from favorites">×</button>').join('');
  if (block) block.hidden = favorites.length === 0;
}
function toggleFavorite() {
  if (!lastNumberSearch) {
    announceCopyStatus('Run a search first.');
    return;
  }
  const query = lastNumberSearch.query;
  const favorites = loadStoredList(FAVORITES_KEY);
  const isFavorite = favorites.includes(query);
  saveStoredList(FAVORITES_KEY, isFavorite ? favorites.filter(v => v !== query) : [query, ...favorites]);
  renderFavorites();
  renderNumberResults(false);
  const btn = document.getElementById('favoriteToggle');
  if (btn && typeof btn.focus === 'function') btn.focus();
  announceCopyStatus(isFavorite ? 'Removed ' + query + ' from favorites.' : 'Added ' + query + ' to favorites.');
}
function wireFavoritesList() {
  const listEl = document.getElementById('numberFavorites');
  if (!listEl) return;
  listEl.addEventListener('click', (e) => {
    const target = e && e.target;
    if (!target) return;
    const runBtn = storedListButton(target, 'favoriteRun', '[data-favorite-run]');
    if (runBtn) {
      runDemoValue(numberInput, numberForm, runBtn.dataset.favoriteRun);
      return;
    }
    const removeBtn = storedListButton(target, 'favoriteRemove', '[data-favorite-remove]');
    if (removeBtn) {
      saveStoredList(FAVORITES_KEY, loadStoredList(FAVORITES_KEY).filter(v => v !== removeBtn.dataset.favoriteRemove));
      renderFavorites();
      renderNumberResults(false);
    }
  });
}
wireFavoritesList();
renderFavorites();

// Comparison tray (#201): pin up to two finalists (best match or any
// All chip, from current or past searches) side by side with number,
// vanity form and matched-word length. Persists on-device; pinning a
// third replaces the oldest with a visible notice.
const COMPARE_KEY = 'wordify.compare.v1';
function loadCompareList() {
  try {
    if (typeof localStorage === 'undefined') return [];
    const parsed = JSON.parse(localStorage.getItem(COMPARE_KEY) || '[]');
    return Array.isArray(parsed)
      ? parsed.filter(e => e && typeof e.q === 'string' && typeof e.v === 'string')
      : [];
  } catch (_) {
    return [];
  }
}
function saveCompareList(list) {
  try {
    if (typeof localStorage === 'undefined') return false;
    localStorage.setItem(COMPARE_KEY, JSON.stringify(list));
    return true;
  } catch (_) {
    return false;
  }
}
function compareWordLength(vanity) {
  const m = /[A-Za-z]+/.exec(vanity);
  return m ? m[0].length : 0;
}
function setCompareNotice(message) {
  const notice = document.getElementById('compareNotice');
  if (notice) notice.textContent = message;
}
function pinToCompare(vanity) {
  if (!lastNumberSearch) {
    announceCopyStatus('Run a search first.');
    return;
  }
  const entry = { q: lastNumberSearch.query, v: vanity };
  const list = loadCompareList();
  if (list.some(e => e.q === entry.q && e.v === entry.v)) {
    setCompareNotice('“' + vanity + '” is already pinned.');
    return;
  }
  let notice = 'Pinned “' + vanity + '” to compare.';
  if (list.length >= 2) {
    const removed = list.shift();
    notice = 'Pinned “' + vanity + '” — oldest (“' + removed.v + '”) replaced.';
  }
  list.push(entry);
  saveCompareList(list);
  renderCompare();
  setCompareNotice(notice);
}
function renderCompare() {
  const tray = document.getElementById('compareTray');
  const grid = document.getElementById('compareGrid');
  if (!tray || !grid) return;
  const list = loadCompareList();
  grid.innerHTML = list.map((e, i) =>
    '<div class="compare-card">' +
    '<p><strong>' + escapeHtml(e.v) + '</strong></p>' +
    '<p class="compare-meta">Number: ' + escapeHtml(e.q) + ' · Word length: ' + compareWordLength(e.v) + '</p>' +
    '<button type="button" class="copy-btn" data-copy="' + escapeHtml(e.v) + '" aria-label="Copy ' + escapeHtml(e.v) + '">Copy</button>' +
    '<button type="button" class="copy-btn transfer-btn" data-transfer-target="panel-words" data-value="' + escapeHtml(e.v) + '">Convert this</button>' +
    '<button type="button" class="copy-btn" data-compare-remove="' + i + '" aria-label="Remove ' + escapeHtml(e.v) + ' from comparison">Remove</button>' +
    '</div>').join('');
  tray.hidden = list.length === 0;
}
const compareGridEl = document.getElementById('compareGrid');
if (compareGridEl) {
  compareGridEl.addEventListener('click', (e) => {
    const target = e && e.target;
    if (!target) return;
    const removeBtn = storedListButton(target, 'compareRemove', '[data-compare-remove]');
    if (removeBtn) {
      const list = loadCompareList();
      const index = Number(removeBtn.dataset.compareRemove);
      if (index >= 0 && index < list.length) {
        const removed = list.splice(index, 1)[0];
        saveCompareList(list);
        renderCompare();
        setCompareNotice('Removed “' + removed.v + '” from comparison.');
        if (list.length === 0) setCompareNotice('');
      }
      return;
    }
    const transferBtn = storedListButton(target, 'transferTarget', '[data-transfer-target]');
    if (transferBtn) {
      transferResultToPanel(transferBtn.dataset.transferTarget, transferBtn.dataset.value || '');
      return;
    }
    const copyBtn = target.dataset && typeof target.dataset.copy === 'string'
      ? target
      : (typeof target.closest === 'function' ? target.closest('[data-copy]') : null);
    if (copyBtn && typeof copyBtn.dataset.copy === 'string') copyResultText(copyBtn.dataset.copy);
  });
}
renderCompare();

// Batch conversion (#191): paste one number per line, get a per-line
// best match or named error. Capped so a huge paste cannot freeze
// the page; dictionary-gated like the single search.
const BATCH_MAX_LINES = 50;
async function runBatchConversion() {
  const input = document.getElementById('batchInput');
  const output = document.getElementById('batchResult');
  if (!input || !output) return;
  const lines = String(input.value || '').split('\n').map(s => s.trim()).filter(Boolean);
  if (!lines.length) {
    output.innerHTML = '';
    announceCopyStatus('Paste at least one number, one per line.');
    return;
  }
  setNumberBusy(true, 'Searching…');
  try {
    await dictionaryReady;
    if (!wordifier) {
      output.innerHTML = '';
      announceCopyStatus('Dictionary not loaded yet — try again in a moment.');
      return;
    }
    const capped = lines.slice(0, BATCH_MAX_LINES);
    const items = capped.map(line => {
      try {
        const best = bestWordificationFromAll(wordifier.allWordifications(line));
        return '<li><strong>' + escapeHtml(line) + '</strong> → ' +
          (best ? escapeHtml(best) : '<span class="demo-result-empty">No wordification found</span>') + '</li>';
      } catch (err) {
        const msg = err instanceof WordifierError ? err.message : 'Invalid number.';
        return '<li><strong>' + escapeHtml(line) + '</strong> → <span class="batch-error">' + escapeHtml(msg) + '</span></li>';
      }
    });
    let html = '<ol class="batch-list">' + items.join('') + '</ol>';
    if (lines.length > BATCH_MAX_LINES) {
      html += '<p class="demo-result-empty">Showing first ' + BATCH_MAX_LINES + ' of ' + lines.length + ' lines — split the list to check the rest.</p>';
    } else {
      html += '<p class="demo-result-empty">' + capped.length + ' number(s) checked.</p>';
    }
    output.innerHTML = html;
  } finally {
    clearNumberBusy();
  }
}
const batchRunBtn = document.getElementById('batchRun');
if (batchRunBtn) {
  batchRunBtn.addEventListener('click', () => { runBatchConversion(); });
}

// Dictionary word checker (#199): single-word yes/no against the
// loaded Trie, same dictionary-gated lifecycle as the Number panel.
// Scope is always stated: absence from the built-in list does not
// make a coined brand word unusable. No conversion is submitted.
const wordCheckForm = document.getElementById('wordCheckForm');
const wordCheckInput = document.getElementById('wordCheckInput');
const wordCheckResult = document.getElementById('wordCheckResult');
if (wordCheckForm && wordCheckInput && wordCheckResult) {
  wordCheckForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const raw = String(wordCheckInput.value || '').trim();
    if (!raw) {
      wordCheckResult.innerHTML = '<p class="demo-result-empty">Type a word to check.</p>';
      return;
    }
    await dictionaryReady;
    if (!dictionaryTrie) {
      wordCheckResult.innerHTML = '<p class="demo-result-empty">Dictionary still loading or failed to load — use Retry loading dictionary above, then check again.</p>';
      return;
    }
    const word = raw.toLowerCase();
    if (!/^[a-z]+$/.test(word)) {
      wordCheckResult.innerHTML = '<p class="demo-result-empty">Only lowercase a–z letters can be checked (got “' + escapeHtml(raw) + '”) — remove digits, spaces and accented letters.</p>';
      return;
    }
    const found = dictionaryTrie.search(word);
    wordCheckResult.innerHTML =
      '<p>' + (found
        ? 'Yes — “' + escapeHtml(word) + '” is in the built-in dictionary.'
        : 'No — “' + escapeHtml(word) + '” is not in the built-in dictionary.') + '</p>' +
      '<p class="demo-result-empty">Scope: built-in word list only. Absence does not mean the word is unusable — coined brand words are simply not in the list.</p>';
  });
}

// Print buttons (#192): delegate to the browser print pipeline; the
// @media print stylesheet keeps only the active panel and results.
function wirePrint(buttonId) {
  const btn = document.getElementById(buttonId);
  if (!btn) return;
  btn.addEventListener('click', () => {
    if (window && typeof window.print === 'function') window.print();
  });
}
wirePrint('numberPrint');
wirePrint('wordsPrint');

// Copy-link (#157): copies the current canonical share URL (built
// from shareState so it is correct even before replaceState runs).
const copyLinkBtn = document.getElementById('copyLinkBtn');
if (copyLinkBtn) {
  copyLinkBtn.addEventListener('click', () => {
    const local = buildShareUrl();
    const href = (window.location && window.location.href) || '';
    const origin = (window.location && window.location.origin) || '';
    const full = origin && local ? origin + local : (href || local || '');
    if (!full) {
      announceCopyStatus('No link to copy yet — run a conversion first.');
      return;
    }
    copyResultText(full, 'Link copied — share it anywhere.');
  });
}

// Keyboard shortcuts (#196): Alt+1 / Alt+2 jump to the Number / Words
// inputs from anywhere except while already typing in a field (so
// typing is never hijacked); Escape in an input returns focus to
// that panel's tab. No conflict with tablist Arrow/Home/End handling,
// which lives on the tab elements themselves.
function focusDemoInput(which) {
  const tabId = which === 'words' ? 'tab-words' : 'tab-number';
  const tab = demoTabs.find(t => t.id === tabId);
  if (tab) activateDemoTab(tab);
  const input = which === 'words' ? wordsInput : numberInput;
  if (input && typeof input.focus === 'function') input.focus();
}
document.addEventListener('keydown', (e) => {
  const target = e && e.target;
  const tag = target && target.tagName ? String(target.tagName).toUpperCase() : '';
  const typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' ||
    !!(target && target.isContentEditable);
  if (e.key === 'Escape') {
    if (typing && (target === numberInput || target === wordsInput)) {
      const tab = document.getElementById(target === numberInput ? 'tab-number' : 'tab-words');
      if (tab && typeof tab.focus === 'function') tab.focus();
      else if (typeof target.blur === 'function') target.blur();
    }
    return;
  }
  if (!e.altKey || typing) return;
  if (e.code === 'Digit1' || e.code === 'Numpad1') {
    if (typeof e.preventDefault === 'function') e.preventDefault();
    focusDemoInput('number');
  } else if (e.code === 'Digit2' || e.code === 'Numpad2') {
    if (typeof e.preventDefault === 'function') e.preventDefault();
    focusDemoInput('words');
  }
});

// Text-size preference (#195): Standard/Large persisted on-device.
// First visit follows the standard default; the choice survives
// reloads and never changes colours (contrast pairs untouched).
const TEXT_SIZE_KEY = 'wordify.textSize.v1';
function applyTextSize(size) {
  const large = size === 'large';
  const root = document.documentElement;
  if (root) {
    if (!root.dataset) root.dataset = {};
    root.dataset.textSize = large ? 'large' : 'standard';
  }
  const btn = document.getElementById('textSizeToggle');
  if (btn) {
    btn.setAttribute('aria-pressed', String(large));
    btn.textContent = large ? 'Standard text' : 'Large text';
  }
}
function storedTextSize() {
  try {
    if (typeof localStorage === 'undefined') return 'standard';
    return localStorage.getItem(TEXT_SIZE_KEY) === 'large' ? 'large' : 'standard';
  } catch (_) {
    return 'standard';
  }
}
applyTextSize(storedTextSize());
const textSizeToggleBtn = document.getElementById('textSizeToggle');
if (textSizeToggleBtn) {
  textSizeToggleBtn.addEventListener('click', () => {
    const root = document.documentElement;
    const next = root && root.dataset && root.dataset.textSize === 'large' ? 'standard' : 'large';
    applyTextSize(next);
    try {
      if (typeof localStorage !== 'undefined') localStorage.setItem(TEXT_SIZE_KEY, next);
    } catch (_) { /* storage unavailable: preference lasts this visit */ }
  });
}

// High-contrast preference (#202): header toggle applying the
// html[data-contrast="high"] token set, persisted on-device with
// aria-pressed. Independent of text-size; forced-colors (#148)
// behaviour is untouched (UA colors still win there).
const CONTRAST_KEY = 'wordify.contrast.v1';
function applyContrastSetting(high) {
  const root = document.documentElement;
  if (root) {
    if (!root.dataset) root.dataset = {};
    root.dataset.contrast = high ? 'high' : 'standard';
  }
  const btn = document.getElementById('contrastToggle');
  if (btn) btn.setAttribute('aria-pressed', String(high));
}
function storedContrast() {
  try {
    if (typeof localStorage === 'undefined') return false;
    return localStorage.getItem(CONTRAST_KEY) === 'high';
  } catch (_) {
    return false;
  }
}
applyContrastSetting(storedContrast());
const contrastToggleBtn = document.getElementById('contrastToggle');
if (contrastToggleBtn) {
  contrastToggleBtn.addEventListener('click', () => {
    const root = document.documentElement;
    const next = !(root && root.dataset && root.dataset.contrast === 'high');
    applyContrastSetting(next);
    try {
      if (typeof localStorage !== 'undefined') localStorage.setItem(CONTRAST_KEY, next ? 'high' : 'standard');
    } catch (_) { /* storage unavailable: preference lasts this visit */ }
  });
}

// Theme preference (#170): cycles system -> light -> dark by default
// following prefers-color-scheme, persisted on-device. Manual choices
// set html[data-theme]; system removes it. aria-pressed marks an
// explicit (non-system) choice. Independent of high contrast (#202).
const THEME_KEY = 'wordify.theme.v1';
const THEME_CYCLE = ['system', 'light', 'dark'];
const THEME_META_COLORS = { light: '#FAFAF8', dark: '#121412' };
function applyThemeSetting(theme) {
  const root = document.documentElement;
  const mode = THEME_CYCLE.includes(theme) ? theme : 'system';
  if (root) {
    if (!root.dataset) root.dataset = {};
    if (mode === 'system') delete root.dataset.theme;
    else root.dataset.theme = mode;
  }
  const btn = document.getElementById('themeToggle');
  if (btn) {
    const label = mode === 'dark' ? 'Dark' : mode === 'light' ? 'Light' : 'System';
    btn.textContent = 'Theme: ' + label;
    btn.setAttribute('aria-label', 'Theme: ' + label.toLowerCase() + ' (click to switch)');
    btn.setAttribute('aria-pressed', String(mode !== 'system'));
  }
  try {
    const meta = document.querySelector && document.querySelector('meta[name="theme-color"]');
    const osDark = !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
    const effectiveDark = mode === 'dark' || (mode === 'system' && osDark);
    if (meta && typeof meta.setAttribute === 'function') {
      meta.setAttribute('content', effectiveDark ? THEME_META_COLORS.dark : THEME_META_COLORS.light);
    }
  } catch (_) { /* meta sync is best-effort */ }
}
function storedTheme() {
  try {
    if (typeof localStorage === 'undefined') return 'system';
    const value = localStorage.getItem(THEME_KEY);
    return THEME_CYCLE.includes(value) ? value : 'system';
  } catch (_) {
    return 'system';
  }
}
applyThemeSetting(storedTheme());
const themeToggleBtn = document.getElementById('themeToggle');
if (themeToggleBtn) {
  themeToggleBtn.addEventListener('click', () => {
    const root = document.documentElement;
    const current = root && root.dataset && root.dataset.theme ? root.dataset.theme : 'system';
    const next = THEME_CYCLE[(THEME_CYCLE.indexOf(current) + 1) % THEME_CYCLE.length];
    applyThemeSetting(next);
    try {
      if (typeof localStorage !== 'undefined') localStorage.setItem(THEME_KEY, next);
    } catch (_) { /* storage unavailable: preference lasts this visit */ }
  });
}

// Clear/reset buttons (#168): wipe input, error and result, then refocus
// the input. Buttons are type="button" in markup, so clear never submits.
function wireClear(buttonId, inputEl, errorEl, resultEl, afterClear) {
  const btn = document.getElementById(buttonId);
  if (!btn) return;
  btn.addEventListener('click', () => {
    inputEl.value = '';
    clearError(errorEl);
    resultEl.innerHTML = '';
    if (typeof afterClear === 'function') afterClear();
    inputEl.focus();
  });
}
wireClear('numberClear', numberInput, numberError, numberResult, () => {
  updateNumberCounter();
  lastNumberSearch = null;
});
wireClear('wordsClear', wordsInput, wordsError, wordsResult);

// One-tap copy for result chips and the Words->Number result (#153).
// Best-match copy is owned by #129; this covers every other visible
// result. Clipboard API first, textarea fallback for non-secure
// contexts; the outcome is announced via #copyStatus, never by
// clobbering the result regions. Copied text is the raw data-copy
// value only (results are alphanumeric by construction).
const copyStatus = document.getElementById('copyStatus');
function announceCopyStatus(message) {
  if (copyStatus) copyStatus.textContent = message;
}
async function copyResultText(text, announcement) {
  let copied = false;
  try {
    if (typeof navigator !== 'undefined' && navigator.clipboard &&
        typeof navigator.clipboard.writeText === 'function') {
      await navigator.clipboard.writeText(text);
      copied = true;
    }
  } catch (_) {
    copied = false;
  }
  if (!copied) {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      if (document.body && typeof document.body.appendChild === 'function') {
        document.body.appendChild(ta);
      }
      if (typeof ta.select === 'function') ta.select();
      copied = !!(document.execCommand && document.execCommand('copy'));
      if (ta.remove && typeof ta.remove === 'function') ta.remove();
      else if (document.body && ta.parentNode && typeof document.body.removeChild === 'function') {
        document.body.removeChild(ta);
      }
    } catch (_) {
      copied = false;
    }
  }
  announceCopyStatus(copied
    ? (announcement || 'Copied ' + text)
    : 'Copy failed — select the result text to copy it manually.');
  return copied;
}
// Full-set export (#172): the searched number as header line, then
// best match followed by every other match in generation order (all of
// them, not just the rendered page). Text/blob APIs only — results
// never flow through unescaped innerHTML.
function numberExportText() {
  if (!lastNumberSearch) return '';
  const lines = [lastNumberSearch.query];
  if (lastNumberSearch.best) lines.push(lastNumberSearch.best);
  for (const w of lastNumberSearch.others) lines.push(w);
  return lines.join('\n');
}
async function copyAllResults() {
  if (!lastNumberSearch) { announceCopyStatus('Run a search first.'); return; }
  await copyResultText(numberExportText(),
    'Copied all ' + lastNumberSearch.total + ' result(s) for ' + lastNumberSearch.query + '.');
}
function downloadNumberResults() {
  if (!lastNumberSearch) { announceCopyStatus('Run a search first.'); return; }
  if (typeof Blob === 'undefined' || typeof URL === 'undefined' ||
      typeof URL.createObjectURL !== 'function') {
    announceCopyStatus('Download is not available in this browser — use Copy all instead.');
    return;
  }
  const filename = 'wordify-' + lastNumberSearch.query.replace(/[^0-9A-Za-z]/g, '') + '.txt';
  try {
    const blob = new Blob([numberExportText()], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    if (document.body && typeof document.body.appendChild === 'function') document.body.appendChild(a);
    if (typeof a.click === 'function') a.click();
    if (typeof a.remove === 'function') a.remove();
    if (typeof URL.revokeObjectURL === 'function') URL.revokeObjectURL(url);
    announceCopyStatus('Downloaded ' + filename + '.');
  } catch (_) {
    announceCopyStatus('Download failed — use Copy all instead.');
  }
}
async function shareNumberResults() {
  if (!lastNumberSearch) { announceCopyStatus('Run a search first.'); return; }
  if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
    try {
      await navigator.share({ title: 'Wordify results', text: numberExportText() });
      announceCopyStatus('Shared results.');
    } catch (err) {
      if (err && err.name === 'AbortError') announceCopyStatus('Sharing cancelled.');
      else await copyAllResults();
    }
  } else {
    await copyAllResults();
  }
}
function handleResultCopyClick(e) {
  const target = e && e.target;
  if (!target) return;
  // ASCII preview chip (#175): retry the stripped spelling untouched.
  if (target.dataset && typeof target.dataset.asciiValue === 'string') {
    wordsInput.value = target.dataset.asciiValue;
    clearError(wordsError);
    if (typeof wordsForm.requestSubmit === 'function') wordsForm.requestSubmit();
    else if (typeof wordsForm.dispatchEvent === 'function') {
      wordsForm.dispatchEvent(new Event('submit', { cancelable: true }));
    }
    return;
  }
  // Paginated results (#200): paint the next page, keep focus on the
  // (re-created) Show more button while more remain.
  if (target.dataset && typeof target.dataset.showMore === 'string') {
    if (lastNumberSearch) {
      shownOthersCount = Math.min(lastNumberSearch.others.length, shownOthersCount + RESULTS_PAGE_SIZE);
      renderNumberResults(false);
      const btn = document.getElementById('showMoreResults');
      if (btn && typeof btn.focus === 'function') btn.focus();
    }
    return;
  }
  // Compare pinning (#201).
  if (target.dataset && typeof target.dataset.comparePin === 'string') {
    pinToCompare(target.dataset.comparePin);
    return;
  }
  // Favorite toggle on the best match (#163).
  if (target.dataset && typeof target.dataset.favoriteToggle === 'string') {
    toggleFavorite();
    return;
  }
  // Full-set export actions (#172).
  if (target.dataset && typeof target.dataset.export === 'string') {    if (target.dataset.export === 'copy-all') copyAllResults();
    else if (target.dataset.export === 'download') downloadNumberResults();
    else if (target.dataset.export === 'share') shareNumberResults();
    return;
  }
  // No-match recovery (#165): re-run with the suggested suffix.
  if (target.dataset && typeof target.dataset.retryValue === 'string') {
    numberInput.value = target.dataset.retryValue;
    updateNumberCounter();
    if (typeof numberForm.requestSubmit === 'function') numberForm.requestSubmit();
    else if (typeof numberForm.dispatchEvent === 'function') {
      numberForm.dispatchEvent(new Event('submit', { cancelable: true }));
    }
    return;
  }
  // Transfer between panels (#161) takes precedence when present.
  let transferBtn = null;
  if (target.dataset && typeof target.dataset.transferTarget === 'string') transferBtn = target;
  else if (typeof target.closest === 'function') transferBtn = target.closest('[data-transfer-target]');
  if (transferBtn && transferBtn.dataset && typeof transferBtn.dataset.transferTarget === 'string') {
    transferResultToPanel(transferBtn.dataset.transferTarget, transferBtn.dataset.value || '');
    return;
  }
  let btn = null;
  if (target.dataset && typeof target.dataset.copy === 'string') btn = target;
  else if (typeof target.closest === 'function') btn = target.closest('[data-copy]');
  if (btn && typeof btn.dataset.copy === 'string') copyResultText(btn.dataset.copy);
}
// Fill the other panel, activate its tab and submit there (#161).
// Value assignment (never innerHTML) keeps transferred text data-only;
// destination panels keep their dictionary/max-length rules.
const TRANSFER_PANEL_INPUTS = { 'panel-words': 'wordsInput', 'panel-number': 'numberInput' };
const TRANSFER_PANEL_FORMS = { 'panel-words': 'wordsForm', 'panel-number': 'numberForm' };
function transferResultToPanel(panelId, value) {
  const tab = demoTabs.find(t => t.dataset && t.dataset.target === panelId);
  if (tab) activateDemoTab(tab);
  const input = document.getElementById(TRANSFER_PANEL_INPUTS[panelId] || '');
  const form = document.getElementById(TRANSFER_PANEL_FORMS[panelId] || '');
  if (!input || !form) return;
  input.value = value;
  if (typeof form.requestSubmit === 'function') form.requestSubmit();
  else if (typeof form.dispatchEvent === 'function') form.dispatchEvent(new Event('submit', { cancelable: true }));
  if (typeof input.focus === 'function') input.focus();
}
numberResult.addEventListener('click', handleResultCopyClick);
wordsResult.addEventListener('click', handleResultCopyClick);


function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// example chips
document.querySelectorAll('.example-chip').forEach(chip => {
  chip.addEventListener('click', () => {
    const panel = chip.closest('.demo-panel');
    const form = panel.querySelector('form');
    const input = form.querySelector('.demo-input');
    input.value = chip.dataset.value;
    form.requestSubmit ? form.requestSubmit() : form.dispatchEvent(new Event('submit', { cancelable: true }));
  });
});

// Hero example + Surprise-me pickers (#174): seed each panel from a
// curated pool. Every number-pool entry is verified to produce at
// least one wordification with the bundled dictionary (see
// test_app_surprise_pool.py); words-pool entries always convert.
const SURPRISE_NUMBERS = ['9878724665', '5574992', '7274686', '2327753', '6366843', '48484827'];
const SURPRISE_WORDS = ['9878SCHOOL', '55PIZZA', '55PARTY', '24BOOKS', '37DREAM', '93WORLD'];
function runDemoValue(inputEl, formEl, value) {
  inputEl.value = value;
  if (typeof formEl.requestSubmit === 'function') formEl.requestSubmit();
  else if (typeof formEl.dispatchEvent === 'function') {
    formEl.dispatchEvent(new Event('submit', { cancelable: true }));
  }
}
const heroExample = document.getElementById('heroExample');
if (heroExample) {
  heroExample.addEventListener('click', () => {
    const tab = demoTabs.find(t => t.dataset && t.dataset.target === 'panel-number');
    if (tab) activateDemoTab(tab);
    runDemoValue(numberInput, numberForm, '9878724665');
  });
}
function wireSurprise(buttonId, pool, inputEl, formEl) {
  const btn = document.getElementById(buttonId);
  if (!btn || !pool.length) return;
  btn.addEventListener('click', () => {
    runDemoValue(inputEl, formEl, pool[Math.floor(Math.random() * pool.length)]);
  });
}
wireSurprise('numberSurprise', SURPRISE_NUMBERS, numberInput, numberForm);
wireSurprise('wordsSurprise', SURPRISE_WORDS, wordsInput, wordsForm);

// Restore shareable state last (#157): autoruns execute conversions
// that reference wiring consts initialized above; running this during
// eval (before those consts) would hit TDZ errors in the Words path.
restoreShareState();

// trie search animation
(function () {
  const svg = document.querySelector('.trie-svg');
  if (!svg) return;

  const trieQueryEl = document.getElementById('trieQuery');
  const trieResultEl = document.getElementById('trieResult');

  const edgesByStep = {
    'root-c': 'edge-root-c', 'c-a': 'edge-c-a', 'a-r': 'edge-a-r', 'r-d1': 'edge-r-d1',
    'a-t': 'edge-a-t', 'root-d2': 'edge-root-d2', 'd2-o': 'edge-d2-o', 'o-g': 'edge-o-g',
  };

  const searches = [
    { word: 'CAR', nodes: ['root', 'c', 'a', 'r'], edges: ['root-c', 'c-a', 'a-r'], found: true },
    { word: 'CARD', nodes: ['root', 'c', 'a', 'r', 'd1'], edges: ['root-c', 'c-a', 'a-r', 'r-d1'], found: true },
    { word: 'CARS', nodes: ['root', 'c', 'a', 'r'], edges: ['root-c', 'c-a', 'a-r'], found: false },
    { word: 'CAT', nodes: ['root', 'c', 'a', 't'], edges: ['root-c', 'c-a', 'a-t'], found: true },
    { word: 'DOG', nodes: ['root', 'd2', 'o', 'g'], edges: ['root-d2', 'd2-o', 'o-g'], found: true },
  ];

  function resetTrie() {
    svg.querySelectorAll('.trie-node').forEach(n => n.classList.remove('active', 'found', 'notfound'));
    svg.querySelectorAll('.trie-edge').forEach(e => e.classList.remove('active'));
    trieResultEl.textContent = '';
    trieResultEl.classList.remove('found', 'notfound');
  }

  let cancelled = false;
  let timeouts = [];

  function clearTimers() {
    timeouts.forEach(t => clearTimeout(t));
    timeouts = [];
  }

  function runSearch(entry, onDone) {
    resetTrie();
    trieQueryEl.textContent = entry.word;
    const stepDelay = 450;
    entry.nodes.forEach((nodeId, i) => {
      const t = setTimeout(() => {
        if (cancelled) return;
        if (i > 0) {
          const edgeEl = document.getElementById(edgesByStep[entry.edges[i - 1]]);
          if (edgeEl) edgeEl.classList.add('active');
        }
        const nodeEl = document.getElementById('node-' + nodeId);
        const isLast = i === entry.nodes.length - 1;
        if (isLast) {
          nodeEl.classList.add(entry.found ? 'found' : 'notfound');
          trieResultEl.textContent = entry.found ? `✓ "${entry.word}" found` : `✗ "${entry.word}" not in dictionary`;
          trieResultEl.classList.add(entry.found ? 'found' : 'notfound');
          timeouts.push(setTimeout(onDone, 1400));
        } else {
          nodeEl.classList.add('active');
        }
      }, i * stepDelay);
      timeouts.push(t);
    });
  }

  // Pause/step controls (#173): pause freezes timers and the current
  // frame indefinitely; step renders the next search's final frame
  // instantly and moves focus to the status line. Reduced-motion
  // users keep the static frame and the controls are hidden there.
  let paused = false;
  let currentIndex = 0;
  const pauseBtn = document.getElementById('triePauseBtn');
  const stepBtn = document.getElementById('trieStepBtn');
  const controlsRow = document.getElementById('trieControls');
  function renderFinal(entry) {
    resetTrie();
    trieQueryEl.textContent = entry.word;
    entry.nodes.forEach((nodeId, i) => {
      const nodeEl = document.getElementById('node-' + nodeId);
      if (!nodeEl) return;
      if (i === entry.nodes.length - 1) {
        nodeEl.classList.add(entry.found ? 'found' : 'notfound');
      } else {
        nodeEl.classList.add('active');
      }
    });
    entry.edges.forEach(edgeKey => {
      const edgeEl = document.getElementById(edgesByStep[edgeKey]);
      if (edgeEl) edgeEl.classList.add('active');
    });
    trieResultEl.textContent = entry.found ? `✓ "${entry.word}" found` : `✗ "${entry.word}" not in dictionary`;
    trieResultEl.classList.add(entry.found ? 'found' : 'notfound');
  }
  function setPaused(next) {
    paused = next;
    if (pauseBtn) {
      pauseBtn.setAttribute('aria-pressed', String(paused));
      pauseBtn.textContent = paused ? 'Resume' : 'Pause';
    }
    if (paused) {
      clearTimers();
    } else if (!cancelled) {
      loop(currentIndex);
    }
  }
  if (pauseBtn) {
    pauseBtn.addEventListener('click', () => setPaused(!paused));
  }
  if (stepBtn) {
    stepBtn.addEventListener('click', () => {
      if (!paused) setPaused(true);
      clearTimers();
      currentIndex = (currentIndex + 1) % searches.length;
      renderFinal(searches[currentIndex]);
      if (trieResultEl && typeof trieResultEl.focus === 'function') trieResultEl.focus();
    });
  }

  function loop(index) {
    if (cancelled || paused) return;
    currentIndex = index % searches.length;
    runSearch(searches[currentIndex], () => loop(index + 1));
  }

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (prefersReducedMotion) {
    if (controlsRow) controlsRow.hidden = true;
    const entry = searches[0];
    entry.nodes.forEach(nodeId => document.getElementById('node-' + nodeId).classList.add('active'));
    entry.edges.forEach(edgeKey => document.getElementById(edgesByStep[edgeKey]).classList.add('active'));
    document.getElementById('node-' + entry.nodes[entry.nodes.length - 1]).classList.replace('active', 'found');
    trieQueryEl.textContent = entry.word;
    trieResultEl.textContent = `✓ "${entry.word}" found`;
    trieResultEl.classList.add('found');
  } else if ('IntersectionObserver' in window) {
    let started = false;
    const io = new IntersectionObserver((entries) => {
      entries.forEach(e => {
        if (e.isIntersecting && !started) {
          started = true;
          cancelled = false;
          if (paused) renderFinal(searches[currentIndex]);
          else loop(currentIndex);
        } else if (!e.isIntersecting && started) {
          started = false;
          cancelled = true;
          clearTimers();
          resetTrie();
        }
      });
    }, { threshold: 0.3 });
    io.observe(svg);
  } else {
    loop(0);
  }
})();
