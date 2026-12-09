"""
Module implements Trie Data structure with methods required
"""

class TrieNode:
    """
    Trie Node data structure
    Stores: array of 26: children Trie Nodes
            bool : whether current node is End of the word
    """
    def __init__(self):
        self.children = [None]*26
        self.is_end_of_the_word = False

class Trie:
    """
    Trie Data structure

    methods:
        insert
        search
        search_multi_words
    """
    def __init__(self):
        self.root = self.get_new_node()

    @staticmethod
    def char_to_index(character):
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
    def get_new_node():
        """
        Generate new Trie Node and initialize
        """
        return TrieNode()

    def insert(self, key):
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
            if not current_node.children[index]:
                current_node.children[index] = self.get_new_node()
            current_node = current_node.children[index]
        current_node.is_end_of_the_word = True

    def search(self, key):
        """
        Search whether key is present in the Trie or not
        Return bool
        """
        current_node = self.root
        length = len(key)
        for level in range(length):
            index = self.char_to_index(key[level])
            if not current_node.children[index]:
                return False
            current_node = current_node.children[index]

        return current_node is not None and current_node.is_end_of_the_word

    def search_multi_words(self, key):
        """
        Search whether all words in input string is present or not
        Return bool
        """
        key = key.lower()
        current_node = self.root
        length = len(key)
        temp_ans = False
        for level in range(length):
            index = self.char_to_index(key[level])
            if not current_node.children[index]:
                return False
            current_node = current_node.children[index]
            if current_node.is_end_of_the_word and level != length-1:
                temp_ans = self.search_multi_words(key[level+1:])
                if temp_ans:
                    return True
        # (current_node != None and current_node.is_end_of_the_word) or temp_ans
        return current_node.is_end_of_the_word if current_node is not None else temp_ans
