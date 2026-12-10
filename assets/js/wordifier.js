/**
 * Wordifier, ported from algorithm/wordifier.py, algorithm/dictionary.py and utils/utils.py.
 */
const NUMBER_TO_CHARACTERS = {
  '2': ['A', 'B', 'C'],
  '3': ['D', 'E', 'F'],
  '4': ['G', 'H', 'I'],
  '5': ['J', 'K', 'L'],
  '6': ['M', 'N', 'O'],
  '7': ['P', 'Q', 'R', 'S'],
  '8': ['T', 'U', 'V'],
  '9': ['W', 'X', 'Y', 'Z'],
};

const CHARACTER_TO_NUMBER = {};
for (const [digit, chars] of Object.entries(NUMBER_TO_CHARACTERS)) {
  chars.forEach((char) => { CHARACTER_TO_NUMBER[char] = digit; });
}

const DIGITS_ONLY_MESSAGE = 'Please enter a valid phone number using digits only (0 or 1 are not allowed after the first two digits).';

// Mirrors MAX_NUMBER_LENGTH in algorithm/wordifier.py (#73): cleaned
// input over this length fails fast instead of materialising 3^n-4^n
// combinations. wordsToNumber is linear and intentionally unbounded.
const MAX_NUMBER_LENGTH = 13;

// Raise WordifierError naming the expected string unless value is a
// string. Callers invoke this first (#71), before the #70/#73 checks,
// so '' keeps its #70 error while null/number/object fail clearly.
function requireString(value, name) {
  if (typeof value !== 'string') {
    const got = value === null ? 'null' : Array.isArray(value) ? 'array' : typeof value;
    throw new WordifierError(name + ' must be a string, got ' + got + '.');
  }
}

// Opt-in presentation control (#189), mirroring Python
// _validate_output_case: default 'upper' is byte-identical to canonical.
function checkOutputCase(options) {
  const outputCase = options && options.outputCase !== undefined ? options.outputCase : 'upper';
  if (outputCase !== 'upper' && outputCase !== 'lower') {
    throw new WordifierError("Invalid output_case '" + outputCase + "': expected 'upper' or 'lower'.");
  }
  return outputCase;
}

function findNumberToCharacterMapping(digit) {
  const chars = NUMBER_TO_CHARACTERS[digit];
  // Return a copy (#124): callers must not mutate the shared constant.
  return chars ? [...chars] : null;
}

function removeNonAlphaNumeric(input) {
  requireString(input, 'input');
  // Mirrors Python's re.sub(r'\W+', '', input) (#139): \w keeps ASCII
  // alphanumerics/'_' plus unicode letters/numbers, so non-ASCII
  // non-word punctuation/whitespace (en-dash U+2013, em-dash+NBSP,
  // fullwidth hyphen U+FF0D, ZWSP U+200B) is stripped like ASCII
  // punctuation, while kept unicode letters/digits/'_' survive
  // cleaning and are rejected by _isValidQuery's digits-only check.
  return input.replace(/[^\p{L}\p{N}_]+/gu, '');
}

function stringToNumber(text) {
  requireString(text, 'text');
  let ans = '';
  for (const char of text) {
    // #69: reject non-ASCII letters instead of silently passing
    // them through (e.g. 'café' -> '223é'). \p{L} mirrors Python's
    // str.isalpha(); non-letters keep passing through unchanged.
    if (/[^\x00-\x7F]/.test(char) && /\p{L}/u.test(char)) {
      throw new WordifierError(
        "Unsupported character '" + char + "': only ASCII letters (A-Z, a-z) are supported.",
      );
    }
    if (/[a-zA-Z]/.test(char)) {
      ans += CHARACTER_TO_NUMBER[char.toUpperCase()];
    } else {
      ans += char;
    }
  }
  return ans;
}

function findAllCombinations(queryNumber) {
  if (!queryNumber) {
    throw new WordifierError('Cannot find combinations for an empty number.');
  }
  const allCombinations = [];
  let ans = findNumberToCharacterMapping(queryNumber[0]);
  if (!ans) {
    throw new WordifierError(DIGITS_ONLY_MESSAGE);
  }
  let currAns = [];
  for (let iterator = 1; iterator < queryNumber.length; iterator++) {
    const chars = findNumberToCharacterMapping(queryNumber[iterator]);
    if (!chars) {
      throw new WordifierError(DIGITS_ONLY_MESSAGE);
    }
    for (const eachAns of ans) {
      for (const char of chars) {
        currAns.push(eachAns + char);
        allCombinations.push(eachAns + char);
      }
    }
    ans = currAns;
    currAns = [];
  }
  return allCombinations;
}

class WordifierError extends Error {}

class Wordifier {
  constructor(trie) {
    this.trie = trie;
  }

  _isValidQuery(numberQuery) {
    // Messages keep historical prefixes and append cleaned value /
    // offending position (#185), mirroring algorithm/wordifier.py.
    for (let i = 0; i < numberQuery.length; i++) {
      const ch = numberQuery[i];
      if (ch < '0' || ch > '9') {
        throw new WordifierError(DIGITS_ONLY_MESSAGE +
          " (found '" + ch + "' at cleaned position " + (i + 1) +
          " of '" + numberQuery + "')");
      }
    }
    if (numberQuery.length < 3) {
      throw new WordifierError('Number must clean to at least 3 characters to wordify.' +
        " (cleaned '" + numberQuery + "' has length " + numberQuery.length + ')');
    }
    if (numberQuery.length > MAX_NUMBER_LENGTH) {
      throw new WordifierError('Number must clean to at most ' + MAX_NUMBER_LENGTH + ' characters to wordify.' +
        " (cleaned '" + numberQuery + "' has length " + numberQuery.length + ')');
    }
    for (let i = 2; i < numberQuery.length; i++) {
      if (numberQuery[i] === '0' || numberQuery[i] === '1') {
        throw new WordifierError('Digits after the first two cannot contain 0 or 1.' +
          " (found '" + numberQuery[i] + "' at cleaned position " + (i + 1) +
          " of '" + numberQuery + "')");
      }
    }
    return true;
  }

  // Blocklist removal (#188), mirroring Python
  // Wordifier.remove_single_word_from_dictionary: returns true when
  // the word was present (now excluded from search), false if absent.
  removeSingleWordFromDictionary(word) {
    return this.trie.remove(word);
  }

  checkWordsAgainstDictionary(allCombinations) {
    const foundWords = [];
    for (const combination of allCombinations) {
      if (this.trie.searchMultiWords(combination.toLowerCase())) {
        foundWords.push(combination);
      }
    }
    return foundWords;
  }

  allWordifications(number, options) {
    requireString(number, 'number');
    const outputCase = checkOutputCase(options);
    const query = removeNonAlphaNumeric(number);
    this._isValidQuery(query);
    const result = [];
    for (let i = 2; i < query.length; i++) {
      const queryToCombinations = query.slice(i);
      const allCombinations = findAllCombinations(queryToCombinations);
      const words = this.checkWordsAgainstDictionary(allCombinations);
      for (const word of words) {
        const ans = query.slice(0, i) + word + query.slice(i + word.length);
        result.push(outputCase === 'lower' ? ans.toLowerCase() : ans);
      }
    }
    return result;
  }

  numberToWords(number, options) {
    requireString(number, 'number');
    const outputCase = checkOutputCase(options);
    const query = removeNonAlphaNumeric(number);
    this._isValidQuery(query);
    let result = '';
    let lastWord = '';
    for (let i = 2; i < query.length; i++) {
      const queryToCombinations = query.slice(i);
      const allCombinations = findAllCombinations(queryToCombinations);
      const words = this.checkWordsAgainstDictionary(allCombinations);
      for (const word of words) {
        const ans = query.slice(0, i) + word + query.slice(i + word.length);
        if (word.length >= lastWord.length) {
          result = ans;
          lastWord = word;
        }
      }
    }
    return outputCase === 'lower' ? result.toLowerCase() : result;
  }

  // Opt-in ranked results (#180), mirroring Python
  // ranked_wordifications: dedupe (first occurrence), filter by
  // minimum matched-word length, stable sort by matched length desc
  // (generation-order tiebreak), then limit. Defaults unchanged.
  rankedWordifications(number, options) {
    requireString(number, 'number');
    const opts = options || {};
    const limit = opts.limit !== undefined ? opts.limit : null;
    const minWordLength = opts.minWordLength !== undefined ? opts.minWordLength : 1;
    if (limit !== null) {
      if (typeof limit !== 'number' || !Number.isInteger(limit)) {
        throw new WordifierError('limit must be an integer or None.');
      }
      if (limit < 1) {
        throw new WordifierError('limit must be a positive integer or None.');
      }
    }
    if (typeof minWordLength !== 'number' || !Number.isInteger(minWordLength)) {
      throw new WordifierError('min_word_length must be an integer.');
    }
    if (minWordLength < 1) {
      throw new WordifierError('min_word_length must be a positive integer.');
    }
    const unique = [...new Set(this.allWordifications(number))];
    const matchedLength = (ans) => {
      const m = /[A-Za-z]+/.exec(ans);
      return m ? m[0].length : 0;
    };
    const ranked = unique.filter(ans => matchedLength(ans) >= minWordLength);
    ranked.sort((a, b) => matchedLength(b) - matchedLength(a));
    return limit !== null ? ranked.slice(0, limit) : ranked;
  }

  // Explain the best wordification (#183), mirroring Python
  // explain_wordification: null when no match; otherwise prefix /
  // word / segments (longest-first) / suffix / matchedLength /
  // result for the numberToWords winner (later-tie-wins).
  explainWordification(number) {
    requireString(number, 'number');
    const query = removeNonAlphaNumeric(number);
    this._isValidQuery(query);
    let result = '';
    let resultWord = '';
    let resultStart = 2;
    let lastWord = '';
    for (let i = 2; i < query.length; i++) {
      const queryToCombinations = query.slice(i);
      const allCombinations = findAllCombinations(queryToCombinations);
      const words = this.checkWordsAgainstDictionary(allCombinations);
      for (const word of words) {
        const ans = query.slice(0, i) + word + query.slice(i + word.length);
        if (word.length >= lastWord.length) {
          result = ans;
          resultWord = word;
          resultStart = i;
          lastWord = word;
        }
      }
    }
    if (!result) {
      return null;
    }
    const segments = this.trie.segmentWords(resultWord.toLowerCase()) || [resultWord.toLowerCase()];
    return {
      input: number,
      cleaned: query,
      prefix: query.slice(0, resultStart),
      word: resultWord,
      segments,
      suffix: query.slice(resultStart + resultWord.length),
      matchedLength: resultWord.length,
      result,
    };
  }

  static wordsToNumber(queryString, options) {
    requireString(queryString, 'queryString');
    const digitsOnly = options && options.digitsOnly !== undefined ? options.digitsOnly : false;
    if (typeof digitsOnly !== 'boolean') {
      throw new WordifierError('digits_only must be a boolean.');
    }
    if (!queryString) {
      throw new WordifierError('Cannot convert an empty string to a number.');
    }
    const result = stringToNumber(queryString);
    return digitsOnly ? result.replace(/[^0-9]/g, '') : result;
  }
}
