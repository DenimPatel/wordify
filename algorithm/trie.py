"""
Module implements Trie Data structure with methods required
"""
from __future__ import annotations


class TrieNode:
    """
    Trie Node data structure
    Stores: array of 26: children Trie Nodes
            bool : whether current node is End of the word
    """
    def __init__(self) -> None:
        self.children: list[TrieNode | None] = [None] * 26
        self.is_end_of_the_word = False

class Trie:
    """
    Trie Data structure

    methods:
        insert
        search
        search_multi_words
    """
    def __init__(self) -> None:
        self.root = self.get_new_node()

    @staticmethod
    def char_to_index(character: str) -> int:
        """
        Find index based on character value
        Linear mapping:
            a -> 0
            z -> 25
        """
        index = ord(character)-ord('a')
        if not 0 <= index < 26:
            raise ValueError(
                f"Invalid character {character!r}: Trie only supports 'a'-'z'")
        return index

    @staticmethod
    def get_new_node() -> TrieNode:
        """
        Generate new Trie Node and initialize
        """
        return TrieNode()

    def insert(self, key: str) -> None:
        """
        Insert key value into Trie Data structure

        Rejects non-string keys (TypeError naming str) and the empty
        string (ValueError) before touching any node (#120): an empty
        insert must not mark the root end-of-word.
        """
        if not isinstance(key, str):
            raise TypeError(
                f"Trie.insert key must be str, got {type(key).__name__}.")
        if not key:
            raise ValueError("Cannot insert an empty string into the Trie.")
        for character in key:
            self.char_to_index(character)
        current_node = self.root
        length = len(key)
        for level in range(length):
            index = self.char_to_index(key[level])
            child = current_node.children[index]
            if child is None:
                child = self.get_new_node()
                current_node.children[index] = child
            current_node = child
        current_node.is_end_of_the_word = True

    def remove(self, key: str) -> bool:
        """
        Remove a word from the Trie, returning True if it was present.

        Validation mirrors insert (#188): non-string keys raise
        TypeError and empty/invalid keys raise ValueError before any
        node is touched. Removal clears only the end-of-word flag:
        shared prefixes stay intact (removing 'car' keeps 'card'
        searchable), and removing an absent word (missing path or a
        non-word prefix such as 'ca') returns False with no mutation.
        Physical node pruning is intentionally not done; stale nodes
        are inert because every lookup checks the end-of-word flag.
        """
        if not isinstance(key, str):
            raise TypeError(
                f"Trie.remove key must be str, got {type(key).__name__}.")
        if not key:
            raise ValueError("Cannot remove an empty string from the Trie.")
        for character in key:
            self.char_to_index(character)
        current_node: TrieNode | None = self.root
        for index in (self.char_to_index(c) for c in key):
            if current_node is None:
                return False
            current_node = current_node.children[index]
        if current_node is None or not current_node.is_end_of_the_word:
            return False
        current_node.is_end_of_the_word = False
        return True

    def search(self, key: str) -> bool:
        """
        Search whether key is present in the Trie or not
        Return bool
        """
        current_node: TrieNode | None = self.root
        length = len(key)
        for level in range(length):
            index = self.char_to_index(key[level])
            if current_node is None:
                return False
            current_node = current_node.children[index]

        return current_node is not None and current_node.is_end_of_the_word

    def search_multi_words(self, key: str) -> bool:
        """
        Search whether all words in input string is present or not
        Return bool

        Iterative DP over positions (#125): reachable[i] means
        key[:i] segments into dictionary words. From each reachable
        position walk the Trie until a child is missing, marking
        each end-of-word position reachable. This is bounded by
        positions x longest word (no exponential backtracking on
        adversarial inputs) and uses no recursion (deep inputs are
        safe). Empty input keeps the original root-flag result
        (False on a fresh Trie).
        """
        key = key.lower()
        length = len(key)
        if length == 0:
            return self.root.is_end_of_the_word
        reachable = [False] * (length + 1)
        reachable[0] = True
        for start in range(length):
            if not reachable[start]:
                continue
            current_node: TrieNode | None = self.root
            for level in range(start, length):
                if current_node is None:
                    break
                index = self.char_to_index(key[level])
                current_node = current_node.children[index]
                if current_node is None:
                    break
                if current_node.is_end_of_the_word:
                    reachable[level + 1] = True
        return reachable[length]
