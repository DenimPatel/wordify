"""
Module implements Dictionary data structure to store Englist words
Methods:
    Add words from txt
    add single word
    search word in dictionary
    search string consist of multiply words
"""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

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
    def __init__(self) -> None:
        self.data = Trie()
        self.total_count = 0

    def __len__(self) -> int:
        """
        Return the length of Dictionary
        """
        return self.total_count

    def _validated_tokens(self, tokens: Iterable[str], normalize_case: bool = False) -> list[str]:
        """
        Validate raw tokens and return cleaned unique-agnostic list.

        Shared by the txt loader and the iterable loader (#181):
        items are stripped, blank items skipped, case-normalized
        when requested, and every remaining character validated
        against 'a'-'z' BEFORE any insert (atomicity). Non-string
        items raise TypeError naming the index; invalid words raise
        ValueError naming the original token plus the bundled hint.
        """
        processed = []
        for index, token in enumerate(tokens):
            if not isinstance(token, str):
                raise TypeError(
                    f"words[{index}] must be str, got {type(token).__name__}.")
            cleaned = token.strip()
            if normalize_case:
                cleaned = cleaned.lower()
            if not cleaned:
                continue
            for character in cleaned:
                try:
                    Trie.char_to_index(character)
                except ValueError:
                    raise ValueError(
                        f"Invalid dictionary word {token!r}: "
                        "Trie only supports 'a'-'z'. Hint: use lowercase "
                        "a-z words, or the bundled dictionary via "
                        "load_bundled_dictionary().") from None
            processed.append(cleaned)
        return processed

    def _insert_tokens(self, processed: list[str]) -> int:
        """Insert validated tokens, counting only new unique words."""
        added = 0
        for token in processed:
            if self.data.search(token):
                continue
            self.data.insert(token)
            self.total_count = self.total_count + 1
            added += 1
        return added

    def add_to_dictionary_from_txt(self, dict_name: str | Path, normalize_case: bool = False) -> None:
        """
        Import information from txt file
        which contains words in each line

        Blank/whitespace-only lines are skipped, so CRLF files and
        trailing blank lines load like LF files (issue #72). Only
        the first token of each line is inserted: with
        normalize_case=False (default) tokens are verbatim and
        outside 'a'-'z' (e.g. uppercase) raise ValueError from the
        Trie, per the documented #9 case policy; with
        normalize_case=True (#181) tokens are lowercased first.
        ``dict_name`` may be a str or os.PathLike (#181).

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
        processed = self._validated_tokens(tokens, normalize_case)
        self._insert_tokens(processed)

    def add_words_from_iterable(self, words: Iterable[str], normalize_case: bool = False) -> int:
        """
        Add words from any iterable of strings (#181).

        For notebook/CSV/generated word lists that should not need a
        temp txt file. Each item is stripped; blank items are
        skipped. Unlike txt lines, an item is the whole word (no
        first-token split), so embedded spaces are invalid unless
        they are the stripped edges. With normalize_case=True items
        are lowercased before validation; the default is the strict
        a-z policy. Atomic: all items are validated before any
        insert, so a failure leaves the dictionary unchanged.
        Returns the number of NEW unique words added.

        A bare string/bytes value is rejected (it would iterate
        characters, not words); non-string items raise TypeError.
        """
        if isinstance(words, (str, bytes)) or words is None:
            raise TypeError(
                "words must be an iterable of strings, not a single string.")
        try:
            tokens = list(words)
        except TypeError:
            raise TypeError(
                f"words must be an iterable of strings, got {type(words).__name__}.") from None
        processed = self._validated_tokens(tokens, normalize_case)
        return self._insert_tokens(processed)

    def clear(self) -> None:
        """Remove every word (#181); len() becomes 0."""
        self.data = Trie()
        self.total_count = 0

    def add_single_word(self, word_to_add: str) -> None:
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

    def remove_single_word(self, word_to_remove: str) -> bool:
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

    def segment_words(self, key: str) -> list[str] | None:
        """
        Segment a lowercase key into dictionary words, or None (#183).

        Thin wrapper over Trie.segment_words (longest-first
        deterministic reconstruction); see there for semantics.
        """
        return self.data.segment_words(key)

    def search(self, word_to_search: str) -> bool:
        """
        Search a word in dictionary
        """
        return self.data.search(word_to_search)

    def search_multi_words(self, multi_words: str) -> bool:
        """
        Search whether all words containing in string is present
        """
        return self.data.search_multi_words(multi_words)
