/**
 * Trie data structure, ported from algorithm/trie.py.
 */
class TrieNode {
  constructor() {
    this.children = new Array(26).fill(null);
    this.isEndOfWord = false;
  }
}

class Trie {
  constructor() {
    this.root = new TrieNode();
  }

  static charToIndex(character) {
    const index = character.charCodeAt(0) - 'a'.charCodeAt(0);
    if (index < 0 || index > 25) {
      throw new Error(`Invalid character ${JSON.stringify(character)}: Trie only supports 'a'-'z'.`);
    }
    return index;
  }

  insert(key) {
    // Reject non-string/empty keys before touching any node (#120,
    // mirroring algorithm/trie.py): an empty insert must not mark
    // the root end-of-word.
    if (typeof key !== 'string') {
      const got = key === null ? 'null' : Array.isArray(key) ? 'array' : typeof key;
      throw new TypeError(`Trie.insert key must be a string, got ${got}.`);
    }
    if (key.length === 0) {
      throw new Error('Cannot insert an empty string into the Trie.');
    }
    for (let level = 0; level < key.length; level++) {
      Trie.charToIndex(key[level]);
    }
    let currentNode = this.root;
    for (let level = 0; level < key.length; level++) {
      const index = Trie.charToIndex(key[level]);
      if (!currentNode.children[index]) {
        currentNode.children[index] = new TrieNode();
      }
      currentNode = currentNode.children[index];
    }
    currentNode.isEndOfWord = true;
  }

  remove(key) {
    // Mirrors algorithm/trie.py remove (#188): validation runs before
    // any node is touched (non-string -> TypeError, empty/invalid ->
    // Error, the deliberate Trie asymmetry); only the end-of-word
    // flag is cleared, so shared prefixes stay searchable.
    if (typeof key !== 'string') {
      const got = key === null ? 'null' : Array.isArray(key) ? 'array' : typeof key;
      throw new TypeError(`Trie.remove key must be a string, got ${got}.`);
    }
    if (key.length === 0) {
      throw new Error('Cannot remove an empty string from the Trie.');
    }
    for (let level = 0; level < key.length; level++) {
      Trie.charToIndex(key[level]);
    }
    let currentNode = this.root;
    for (let level = 0; level < key.length; level++) {
      const index = Trie.charToIndex(key[level]);
      if (!currentNode.children[index]) {
        return false;
      }
      currentNode = currentNode.children[index];
    }
    if (!currentNode.isEndOfWord) {
      return false;
    }
    currentNode.isEndOfWord = false;
    return true;
  }

  search(key) {
    let currentNode = this.root;
    for (let level = 0; level < key.length; level++) {
      const index = Trie.charToIndex(key[level]);
      if (!currentNode.children[index]) {
        return false;
      }
      currentNode = currentNode.children[index];
    }
    return currentNode !== null && currentNode.isEndOfWord;
  }

  // Segment a lowercase key entirely into dictionary words (#183),
  // mirroring algorithm/trie.py segment_words: bounded suffix DP,
  // then longest completable word at each position. Null when no
  // full segmentation exists; [] for empty key iff root is word-end.
  segmentWords(key) {
    for (let level = 0; level < key.length; level++) {
      Trie.charToIndex(key[level]);
    }
    const length = key.length;
    if (length === 0) {
      return this.root.isEndOfWord ? [] : null;
    }
    const completable = new Array(length + 1).fill(false);
    completable[length] = true;
    for (let start = length - 1; start >= 0; start--) {
      let node = this.root;
      for (let level = start; level < length; level++) {
        if (node === null) break;
        node = node.children[Trie.charToIndex(key[level])] || null;
        if (node === null) break;
        if (node.isEndOfWord && completable[level + 1]) {
          completable[start] = true;
          break;
        }
      }
    }
    if (!completable[0]) {
      return null;
    }
    const segments = [];
    let pos = 0;
    while (pos < length) {
      let node = this.root;
      let bestEnd = null;
      for (let level = pos; level < length; level++) {
        if (node === null) break;
        node = node.children[Trie.charToIndex(key[level])] || null;
        if (node === null) break;
        if (node.isEndOfWord && completable[level + 1]) {
          bestEnd = level + 1;
        }
      }
      if (bestEnd === null) return null;
      segments.push(key.slice(pos, bestEnd));
      pos = bestEnd;
    }
    return segments;
  }

  searchMultiWords(key) {
    // Iterative DP over positions (#125), mirroring
    // algorithm/trie.py: reachable[i] means key.slice(0, i)
    // segments into dictionary words. Bounded by positions x
    // longest word, no recursion. Empty input keeps the original
    // root-flag result (false on a fresh Trie).
    key = key.toLowerCase();
    const length = key.length;
    if (length === 0) {
      return this.root.isEndOfWord;
    }
    const reachable = new Array(length + 1).fill(false);
    reachable[0] = true;
    for (let start = 0; start < length; start++) {
      if (!reachable[start]) {
        continue;
      }
      let currentNode = this.root;
      for (let level = start; level < length; level++) {
        const index = Trie.charToIndex(key[level]);
        if (!currentNode.children[index]) {
          break;
        }
        currentNode = currentNode.children[index];
        if (currentNode.isEndOfWord) {
          reachable[level + 1] = true;
        }
      }
    }
    return reachable[length];
  }
}
