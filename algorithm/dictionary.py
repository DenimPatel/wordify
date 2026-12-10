"""
Module implements Dictionary data structure to store Englist words
Methods:
    Add words from txt
    add single word
    search word in dictionary
    search string consist of multiply words
"""
from algorithm.trie import Trie


class Dictionary:
    """
    Dictionary DS
    Mehods:
        len(object)
        add_single_word
        add_to_dictionary_from_txt
        search
        search_multi_words
    """
    def __init__(self):
        self.data = Trie()
        self.total_count = 0

    def __len__(self):
        """
        Return the length of Dictionary
        """
        return self.total_count

    def add_to_dictionary_from_txt(self, dict_name):
        """
        Import information from txt file
        which contains words in each line

        Blank/whitespace-only lines are skipped, so CRLF files and
        trailing blank lines load like LF files (issue #72). Only
        the first token of each line is inserted, verbatim: tokens
        outside 'a'-'z' (e.g. uppercase) raise ValueError from the
        Trie, per the documented #9 case policy.

        Atomic (#120): every line's first token is validated before
        any insert, so an invalid token on any line raises ValueError
        naming that token and leaves the dictionary unchanged.

        Deduplication (#126): a token already in the dictionary --
        whether inserted earlier via add_single_word, an earlier
        line of this file, or an earlier load -- is counted once;
        len() is the number of unique words. Deduplication happens
        in the insert phase, after validation, so a duplicate valid
        line never masks an invalid token elsewhere in the file.
        """
        try:
            with open(dict_name, encoding='utf-8') as file:
                tokens = []
                for line in file:
                    parts = line.split()
                    if not parts:
                        continue
                    tokens.append(parts[0])
        except FileNotFoundError:
            # Name the path and the bundled alternative (#185) while
            # keeping the FileNotFoundError type callers catch (the
            # Wordifier bundled-basename fallback keys on it).
            raise FileNotFoundError(
                f"Dictionary file not found: {dict_name!r}. Check the "
                "path, or use load_bundled_dictionary() for the "
                "packaged dictionary.") from None
        for token in tokens:
            for character in token:
                try:
                    Trie.char_to_index(character)
                except ValueError:
                    raise ValueError(
                        f"Invalid dictionary word {token!r}: "
                        "Trie only supports 'a'-'z'. Hint: use lowercase "
                        "a-z words, or the bundled dictionary via "
                        "load_bundled_dictionary().") from None
        for token in tokens:
            if self.data.search(token):
                continue
            self.data.insert(token)
            self.total_count = self.total_count + 1

    def add_single_word(self, word_to_add):
        """
        Insert one word into dictionary

        Rejects non-string words (TypeError naming str) and the empty
        string (ValueError) with no state mutation (#120); the Trie
        enforces the same policy.

        Re-adding a word already present is a no-op for the count
        (#126): len() counts unique words only, so duplicate calls
        do not inflate it. The search-first check also validates
        characters (ValueError for tokens outside 'a'-'z', as the
        Trie insert did) before any mutation.
        """
        if not isinstance(word_to_add, str):
            raise TypeError(
                f"word_to_add must be str, got {type(word_to_add).__name__}.")
        if not word_to_add:
            raise ValueError("Cannot add an empty word to the dictionary.")
        if self.data.search(word_to_add):
            return
        self.data.insert(word_to_add)
        self.total_count = self.total_count + 1

    def remove_single_word(self, word_to_remove):
        """
        Remove one word from the dictionary (#188, blocklist support).

        Returns True if the word was present (``len()`` decrements
        only then, since it counts unique words) and False if it was
        absent. Rejects non-string words (TypeError naming str) and
        the empty string (ValueError) with no state mutation; words
        outside 'a'-'z' raise ValueError from Trie validation before
        any mutation. Removing then re-adding a word restores it.
        """
        if not isinstance(word_to_remove, str):
            raise TypeError(
                f"word_to_remove must be str, got {type(word_to_remove).__name__}.")
        if not word_to_remove:
            raise ValueError("Cannot remove an empty word from the dictionary.")
        if not self.data.search(word_to_remove):
            return False
        self.data.remove(word_to_remove)
        self.total_count = self.total_count - 1
        return True

    def search(self, word_to_search):
        """
        Search a word in dictionary
        """
        return self.data.search(word_to_search)

    def search_multi_words(self, multi_words):
        """
        Search whether all words containing in string is present
        """
        return self.data.search_multi_words(multi_words)
