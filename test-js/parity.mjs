// Node test harness for JS/Python parity fixtures (issue #100).
//
// Exact run command (from repo root):
//   node test-js/parity.mjs
//
// No dependencies beyond node:* builtins; no server/browser; completes
// in a few seconds. assets/js/*.js are classic scripts with no exports,
// so they are loaded into a vm context (same pattern as the pytest
// harnesses in test/test_*_js.py), and the trie is built from the real
// data/words.json, as app.js does. Exits 0 on pass; an uncaught
// node:assert failure exits non-zero.
//
// Scope: the canonical parity fixtures mandated by #100, plus
// representative error behaviour from #68 (Trie backtick), #69
// (non-ASCII letters), #70
// (empty/short inputs), #71 (non-string inputs), #73 (max-length
// guard) and #113 (non-digit inputs). The exhaustive error matrices
// still live in the pytest JS harnesses (test/test_wordifier_*_js.py,
// test/test_trie_js_backtick.py); this file is the standalone,
// repeatable runner for anyone changing either port.

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const ctx = { console };
ctx.globalThis = ctx;
vm.createContext(ctx);
for (const rel of ['assets/js/trie.js', 'assets/js/wordifier.js']) {
  vm.runInContext(fs.readFileSync(path.join(repoRoot, rel), 'utf8'), ctx, { filename: rel });
}
// Class declarations in a vm script do not attach to the global object;
// capture them explicitly so the outer module can assert on them.
vm.runInContext('globalThis.__exports = { Trie, Wordifier, WordifierError, findNumberToCharacterMapping, findAllCombinations };', ctx);
const { Trie, Wordifier, WordifierError, findNumberToCharacterMapping, findAllCombinations } = ctx.__exports;

const words = JSON.parse(fs.readFileSync(path.join(repoRoot, 'data/words.json'), 'utf8'));
assert.ok(Array.isArray(words) && words.length > 0, 'data/words.json must be a non-empty array');
const wordSet = new Set(words);
for (const required of ['school', 'strain', 'train', 'pizza']) {
  assert.ok(wordSet.has(required), `data/words.json must contain ${required}`);
}
const trie = new Trie();
for (const word of words) {
  trie.insert(word);
}
const wordifier = new Wordifier(trie);

// Arrays returned from the vm context carry the vm realm's prototype,
// which deepStrictEqual rejects; spread them into host arrays first.
const fromVm = (arr) => [...arr];

function expectWordifierError(label, fn, pattern) {
  let err;
  try {
    fn();
  } catch (e) {
    err = e;
  }
  assert.ok(err, `${label}: expected WordifierError, but nothing was thrown`);
  assert.ok(
    err instanceof WordifierError,
    `${label}: expected WordifierError, got ${err.constructor.name}: ${err.message}`,
  );
  if (pattern) {
    assert.match(err.message, pattern, `${label}: unexpected message`);
  }
}

// Canonical parity fixtures (#100 criterion 1; identical expectations
// to the Python results in test/test_wordifier.py and run_code.py).
assert.strictEqual(wordifier.numberToWords('9878724665'), '9878SCHOOL');
assert.deepStrictEqual(fromVm(wordifier.allWordifications('9878724665')), [
  '98STRAIN65',
  '987TRAIN65',
  '9878SCHOOL',
]);
assert.strictEqual(Wordifier.wordsToNumber('55PIZZA'), '5574992');
assert.strictEqual(wordifier.numberToWords('5574992'), '55PIZZA');
// Punctuation is stripped before validation, as in Python (#113).
assert.strictEqual(wordifier.numberToWords('(987) 872-4665'), '9878SCHOOL');
// #139: non-ASCII punctuation/whitespace that Python's \W strips
// (en-dash, em-dash+NBSP, fullwidth hyphen, zero-width space) is
// stripped here too, not blanket-rejected; kept-class inputs below
// (#113) still raise.
for (const formatted of [
  '987\u2013872\u20134665',
  '(987)\u2014\u00a0872\u20144665',
  '987\uff0d872\uff0d4665',
  '987\u200b872\u200b4665',
]) {
  assert.strictEqual(wordifier.numberToWords(formatted), '9878SCHOOL', formatted);
  assert.deepStrictEqual(fromVm(wordifier.allWordifications(formatted)), [
    '98STRAIN65',
    '987TRAIN65',
    '9878SCHOOL',
  ], formatted);
}
// At-limit boundary (#73): the 13-digit corpus number still wordifies.
assert.strictEqual(wordifier.numberToWords('7246837468468'), '72INTERIM8468');

// #124 criterion 1: mutating the array returned by
// findNumberToCharacterMapping must not corrupt the shared
// NUMBER_TO_CHARACTERS constant for later lookups/combinations.
{
  const returned = findNumberToCharacterMapping('2');
  returned.push('Z');
  returned.pop();
  returned.push('Z');
  returned.splice(0, 1);
  assert.deepStrictEqual(fromVm(findNumberToCharacterMapping('2')), ['A', 'B', 'C']);
  assert.deepStrictEqual(fromVm(findAllCombinations('22')), [
    'AA', 'AB', 'AC',
    'BA', 'BB', 'BC',
    'CA', 'CB', 'CC',
  ]);
}

// #68: backtick must not alias 'z' via a '-1' expando child, and a
// rejected insert leaves the Trie unchanged (no partial children).
{
  const t = new Trie();
  assert.throws(() => t.insert('`'), /Invalid character/);
  assert.ok(!Object.keys(t.root.children).includes('-1'), "insert('`') created a '-1' child");
  assert.strictEqual(t.search('z'), false);
  assert.throws(() => t.search('`'), /Invalid character/);
  assert.throws(() => t.insert('az`'), /Invalid character/);
  assert.strictEqual(t.root.children[0], null, "insert('az`') left a partial 'a' child");
  assert.strictEqual(t.search('az'), false);
}

// #120: empty/non-string inserts throw with no state mutation, on
// both ports (Python TypeError/ValueError; JS TypeError/Error).
{
  const t = new Trie();
  assert.throws(() => t.insert(''), /empty/i);
  assert.strictEqual(t.search(''), false);
  for (const bad of [null, undefined, 123, ['a'], {}]) {
    assert.throws(() => t.insert(bad), /string/);
    assert.strictEqual(t.search(''), false);
    assert.strictEqual(t.search('a'), false);
  }
  assert.ok(t.root.children.every((child) => child === null), "rejected inserts left children");
  assert.strictEqual(t.root.isEndOfWord, false);
  t.insert('pizza');
  assert.strictEqual(t.search('pizza'), true);
}

// #70: inputs cleaning to <3 chars raise WordifierError (never silent
// ''/[]); wordsToNumber('') raises; a legitimate no-match still
// returns ''/[].
for (const bad of ['', '1', '12', '---']) {
  expectWordifierError(`numberToWords(${JSON.stringify(bad)})`, () => wordifier.numberToWords(bad));
  expectWordifierError(`allWordifications(${JSON.stringify(bad)})`, () => wordifier.allWordifications(bad));
}
expectWordifierError("wordsToNumber('')", () => Wordifier.wordsToNumber(''), /empty/);
assert.strictEqual(wordifier.numberToWords('2222'), '');
assert.deepStrictEqual(fromVm(wordifier.allWordifications('2222')), []);

// #71: non-string inputs raise WordifierError naming the expected
// string type, for every public entry point.
for (const bad of [null, undefined, 123, {}, []]) {
  const label = `${typeof bad}:${String(bad)}`;
  expectWordifierError(`numberToWords ${label}`, () => wordifier.numberToWords(bad), /must be a string/);
  expectWordifierError(`allWordifications ${label}`, () => wordifier.allWordifications(bad), /must be a string/);
  expectWordifierError(`wordsToNumber ${label}`, () => Wordifier.wordsToNumber(bad), /must be a string/);
}

// #73: cleaned input over MAX_NUMBER_LENGTH (13) fails fast naming
// the limit; at-limit input is accepted (no match here, so ''/[]).
for (const bad of ['9'.repeat(100), '2'.repeat(14)]) {
  expectWordifierError(`numberToWords len=${bad.length}`, () => wordifier.numberToWords(bad), /at most 13/);
  expectWordifierError(`allWordifications len=${bad.length}`, () => wordifier.allWordifications(bad), /at most 13/);
}
assert.strictEqual(wordifier.numberToWords('2'.repeat(13)), '');
assert.deepStrictEqual(fromVm(wordifier.allWordifications('2'.repeat(13))), []);

// #113: cleaned inputs containing any non-ASCII-digit character raise
// the digits-only WordifierError (letters, '_', unicode digits/text);
// 0/1 after the first two digits keeps its specific message.
const nonDigitInputs = [
  'abcdefgh',
  'HELLO24',
  '987872466X',
  '987_872_4665',
  'abc',
  'café',
  '²³4567',
  '٩٨٧٨٧٢٤٦٦٥',
  '９８７８７２４６６５',
];
for (const bad of nonDigitInputs) {
  expectWordifierError(`numberToWords(${JSON.stringify(bad)})`, () => wordifier.numberToWords(bad), /digits only/);
  expectWordifierError(`allWordifications(${JSON.stringify(bad)})`, () => wordifier.allWordifications(bad), /digits only/);
}
expectWordifierError("numberToWords('9871054665')", () => wordifier.numberToWords('9871054665'), /cannot contain 0 or 1/);

// #69: non-ASCII letters in words->number raise WordifierError
// naming the unsupported character (parity with Python ValueError);
// no silent pass-through such as '223é'. ASCII behaviour unchanged.
for (const [bad, char] of [['café', 'é'], ['É', 'É'], ['naïve', 'ï']]) {
  expectWordifierError(`wordsToNumber(${JSON.stringify(bad)})`, () => Wordifier.wordsToNumber(bad), /Unsupported/);
  let err;
  try { Wordifier.wordsToNumber(bad); } catch (e) { err = e; }
  assert.ok(err && err.message.includes(char), `wordsToNumber(${JSON.stringify(bad)}) should name '${char}': ${err && err.message}`);
}
assert.strictEqual(Wordifier.wordsToNumber('HELLO'), '43556');
assert.strictEqual(Wordifier.wordsToNumber('18-SUPPORT'), '18-7877678');
assert.strictEqual(Wordifier.wordsToNumber('803-308-hello'), '803-308-43556');

// #125: searchMultiWords is bounded-time and non-recursive. Trie with
// only a/aa/aaa: 'a'*40+'b' is False in under 1s (recursive version
// took 7195ms at 'a'*30+'b'); only 'a': 'a'*5000 is True with no
// RangeError; '' on a fresh Trie is False; helloworld split works.
{
  const advTrie = new Trie();
  for (const word of ['a', 'aa', 'aaa']) advTrie.insert(word);
  const start = Date.now();
  assert.strictEqual(advTrie.searchMultiWords('a'.repeat(40) + 'b'), false);
  assert.ok(Date.now() - start < 1000, 'adversarial searchMultiWords must be < 1s');
  const depthTrie = new Trie();
  depthTrie.insert('a');
  assert.strictEqual(depthTrie.searchMultiWords('a'.repeat(5000)), true);
  assert.strictEqual(new Trie().searchMultiWords(''), false);
  const helloTrie = new Trie();
  helloTrie.insert('hello');
  helloTrie.insert('world');
  assert.strictEqual(helloTrie.searchMultiWords('helloworld'), true);
  assert.strictEqual(helloTrie.searchMultiWords('helloworldx'), false);
}

// #188: word removal/blocklist. Fresh tries only (shared fixture trie
// above stays untouched). Mirrors test/test_word_removal.py exactly:
// remove present/absent/prefix, segmentation reflects removal, and
// removing 'school' changes the canonical best match to STRAIN.
{
  const rmTrie = new Trie();
  for (const word of ['car', 'card', 'cat', 'dog']) rmTrie.insert(word);
  assert.strictEqual(rmTrie.remove('car'), true);
  assert.strictEqual(rmTrie.search('car'), false);
  assert.strictEqual(rmTrie.search('card'), true);
  assert.strictEqual(rmTrie.searchMultiWords('card'), true);
  assert.strictEqual(rmTrie.searchMultiWords('car'), false);
  assert.strictEqual(rmTrie.remove('car'), false);
  assert.strictEqual(rmTrie.remove('ca'), false);
  assert.strictEqual(rmTrie.search('card'), true);
  assert.strictEqual(rmTrie.remove('dog'), true);
  assert.strictEqual(rmTrie.remove('cat'), true);
  rmTrie.insert('car');
  assert.strictEqual(rmTrie.search('car'), true);
  assert.throws(() => rmTrie.remove(''), /Cannot remove an empty string/);
  assert.throws(() => rmTrie.remove('ab`'), /Invalid character/);
  assert.throws(() => rmTrie.remove(5), /Trie\.remove key must be a string/);

  const schoolTrie = new Trie();
  for (const word of words) schoolTrie.insert(word);
  const schoolWordifier = new Wordifier(schoolTrie);
  assert.strictEqual(schoolWordifier.numberToWords('9878724665'), '9878SCHOOL');
  assert.strictEqual(schoolWordifier.removeSingleWordFromDictionary('school'), true);
  assert.strictEqual(schoolWordifier.numberToWords('9878724665'), '98STRAIN65');
  assert.strictEqual(schoolWordifier.removeSingleWordFromDictionary('school'), false);
}

// #189: opt-in output presentation controls. Mirrors
// test/test_output_controls.py: defaults byte-identical, lower case,
// digits-only conversion, identical rejection messages.
{
  assert.strictEqual(wordifier.numberToWords('9878724665'), '9878SCHOOL');
  assert.strictEqual(wordifier.numberToWords('9878724665', { outputCase: 'upper' }), '9878SCHOOL');
  assert.strictEqual(wordifier.numberToWords('9878724665', { outputCase: 'lower' }), '9878school');
  assert.deepStrictEqual(fromVm(wordifier.allWordifications('9878724665', { outputCase: 'lower' })),
    ['98strain65', '987train65', '9878school']);
  assert.strictEqual(wordifier.numberToWords('2222222', { outputCase: 'lower' }), '');
  expectWordifierError('outputCase mixed', () =>
    wordifier.numberToWords('9878724665', { outputCase: 'mixed' }),
    /Invalid output_case 'mixed': expected 'upper' or 'lower'\./);
  expectWordifierError('allWordifications outputCase mixed', () =>
    wordifier.allWordifications('9878724665', { outputCase: 'mixed' }),
    /Invalid output_case 'mixed'/);
  assert.strictEqual(Wordifier.wordsToNumber('18-SUPPORT'), '18-7877678');
  assert.strictEqual(Wordifier.wordsToNumber('18-SUPPORT', { digitsOnly: true }), '187877678');
  assert.strictEqual(Wordifier.wordsToNumber('9878SCHOOL', { digitsOnly: true }), '9878724665');
  expectWordifierError('digitsOnly non-boolean', () =>
    Wordifier.wordsToNumber('55PIZZA', { digitsOnly: 'yes' }),
    /digits_only must be a boolean\./);
}

// #185: enriched validation messages (historical prefixes preserved,
// cleaned value / offending position appended). Mirrors
// test/test_clearer_errors.py (Python prefixes for length/0-1 are
// textually identical; the digits-only prefix is port-specific).
{
  expectWordifierError('short cleaned detail', () =>
    wordifier.numberToWords('98'), /at least 3 characters.*\(cleaned '98' has length 2\)/);
  expectWordifierError('long cleaned detail', () =>
    wordifier.numberToWords('98787246651234'), /at most 13 characters.*has length 14/);
  expectWordifierError('0/1 position detail', () =>
    wordifier.numberToWords('9871054665'),
    /cannot contain 0 or 1\..*\(found '1' at cleaned position 4 of '9871054665'\)/);
  expectWordifierError('non-digit position detail', () =>
    wordifier.numberToWords('98a72'),
    /digits only.*\(found 'a' at cleaned position 3 of '98a72'\)/);
}

// #180: opt-in ranked results. Mirrors test/test_ranked_wordifications.py:
// stable length-desc order (STRAIN before SCHOOL on the tie), limit +
// minimum-length filtering, identical validation messages.
{
  assert.deepStrictEqual(fromVm(wordifier.rankedWordifications('9878724665')),
    ['98STRAIN65', '9878SCHOOL', '987TRAIN65']);
  assert.deepStrictEqual(fromVm(wordifier.rankedWordifications('9878724665', { limit: 2 })),
    ['98STRAIN65', '9878SCHOOL']);
  assert.deepStrictEqual(fromVm(wordifier.rankedWordifications('9878724665', { minWordLength: 6 })),
    ['98STRAIN65', '9878SCHOOL']);
  assert.deepStrictEqual(fromVm(wordifier.rankedWordifications('9878724665', { minWordLength: 7 })), []);
  assert.deepStrictEqual(fromVm(wordifier.rankedWordifications('2222222')), []);
  assert.strictEqual(wordifier.numberToWords('9878724665'), '9878SCHOOL');
  expectWordifierError('ranked limit type', () =>
    wordifier.rankedWordifications('9878724665', { limit: '2' }), /limit must be an integer or None\./);
  expectWordifierError('ranked limit positive', () =>
    wordifier.rankedWordifications('9878724665', { limit: 0 }), /limit must be a positive integer or None\./);
  expectWordifierError('ranked min length type', () =>
    wordifier.rankedWordifications('9878724665', { minWordLength: 1.5 }), /min_word_length must be an integer\./);
  expectWordifierError('ranked min length positive', () =>
    wordifier.rankedWordifications('9878724665', { minWordLength: 0 }), /min_word_length must be a positive integer\./);
}

// #183: explainable metadata. Mirrors test/test_explain_wordification.py:
// canonical tie winner, multi-word segmentation, formatted input,
// no-match null, identical validation. (JS key is matchedLength.)
{
  const explained = wordifier.explainWordification('9878724665');
  assert.strictEqual(explained.input, '9878724665');
  assert.strictEqual(explained.cleaned, '9878724665');
  assert.strictEqual(explained.prefix, '9878');
  assert.strictEqual(explained.word, 'SCHOOL');
  assert.deepStrictEqual([...explained.segments], ['school']);
  assert.strictEqual(explained.suffix, '');
  assert.strictEqual(explained.matchedLength, 6);
  assert.strictEqual(explained.result, '9878SCHOOL');

  const multi = wordifier.explainWordification('9887246724665');
  assert.strictEqual(multi.prefix, '98');
  assert.strictEqual(multi.word, 'TRAINSCHOOL');
  assert.deepStrictEqual([...multi.segments], ['train', 'school']);
  assert.strictEqual(multi.matchedLength, 11);
  assert.strictEqual(multi.result, '98TRAINSCHOOL');

  const formatted = wordifier.explainWordification('(987) 872-4665');
  assert.strictEqual(formatted.input, '(987) 872-4665');
  assert.strictEqual(formatted.cleaned, '9878724665');
  assert.strictEqual(formatted.result, '9878SCHOOL');
  assert.strictEqual(wordifier.explainWordification('2222222'), null);
  expectWordifierError('explain validation', () =>
    wordifier.explainWordification('5550100'), /cannot contain 0 or 1/);

  const segTrie = new Trie();
  for (const word of ['a', 'ab', 'bc', 'c']) segTrie.insert(word);
  assert.deepStrictEqual([...segTrie.segmentWords('abc')], ['ab', 'c']);
  assert.strictEqual(segTrie.segmentWords('abcd'), null);
  assert.strictEqual(segTrie.segmentWords(''), null);
}

console.log(`PASS all JS/Python parity fixtures (${words.length} dictionary words loaded)`);
