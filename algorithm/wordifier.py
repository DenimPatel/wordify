"""
Module provides Wordifier with main functionality:
    wordify number a given phone number
    all possible wordification of given phone number
    convert wordified number to phone number
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from importlib.metadata import version as _dist_version
from pathlib import Path
from typing import Any

from algorithm.dictionary import Dictionary
from utils.utils import (
    bundled_data_path,
    ensure_str_type,
    find_number_to_character_mapping,
    remove_non_alpha_numeric,
    string_to_number,
)

# Maximum cleaned length accepted by number_to_words/all_wordifications.
# find_all_combinations materialises 3^n-4^n strings, so unbounded input
# hangs/OOMs; 13 allows the longest test-corpus numbers (e.g. 13-digit
# 7246837468468, ~1s) while failing fast beyond it. words_to_number is
# linear and intentionally unbounded.
MAX_NUMBER_LENGTH = 13

_LETTER_RUN = re.compile(r"[A-Za-z]+")

# Installed distribution version (#190); falls back to the pyproject
# version for source checkouts that are not installed. Single source:
# algorithm/__init__.py re-exports this as algorithm.__version__.
try:
    __version__ = _dist_version("wordify")
except Exception:
    __version__ = "0.1.0"

__all__ = ["MAX_NUMBER_LENGTH", "Wordifier", "__version__"]


def _validate_output_case(output_case: str) -> str:
    # Opt-in presentation control (#189): default 'upper' preserves
    # canonical output byte-for-byte; anything else is rejected with
    # the same message text the JS port raises as WordifierError.
    if output_case not in ("upper", "lower"):
        raise ValueError(
            f"Invalid output_case {output_case!r}: "
            "expected 'upper' or 'lower'.")
    return output_case

class Wordifier:
    """
    Main methods includes:
        - number_to_words
        - all_wordifications
        - words_to_number
    """
    def __init__(self) -> None:
        self.dictionary = Dictionary()

    @classmethod
    def with_bundled_dictionary(cls) -> Wordifier:
        """
        Return a ready-to-use Wordifier with the bundled dictionary
        already loaded (#176).

        The plain constructor keeps its empty-dictionary default (so
        custom dictionaries can be built incrementally), but forgetting
        ``load_bundled_dictionary()`` used to fail silently with
        ``''``/``[]`` results. This one-call factory is the documented
        common path: it resolves the packaged wordlist via
        ``bundled_data_path()``, so it works installed and from any cwd
        with no checkout-relative paths.
        """
        wordifier = cls()
        wordifier.load_bundled_dictionary()
        return wordifier

    # Introspection (#190): enough state to debug "why did I get ''?"
    # (usually: dictionary never loaded) without reaching into privates.
    # Python-only conveniences: the JS Wordifier wraps a Trie with no
    # word count, so there is no mirrored len/version surface there.
    __version__ = __version__

    def __len__(self) -> int:
        """Number of unique words currently loaded."""
        return len(self.dictionary)

    @property
    def word_count(self) -> int:
        """Unique loaded-word count (same value as ``len(self)``)."""
        return len(self.dictionary)

    @property
    def is_dictionary_loaded(self) -> bool:
        """True once at least one word has been loaded."""
        return len(self.dictionary) > 0

    def __contains__(self, word: object) -> bool:
        """
        ``word in wordifier`` membership test.

        Total predicate (#190): returns False for non-strings, the
        empty string, and words outside 'a'-'z' instead of raising,
        so ``in`` is safe for probing arbitrary user input. Valid
        lowercase words answer by actual dictionary membership.
        """
        if not isinstance(word, str) or not word:
            return False
        try:
            return self.dictionary.search(word)
        except ValueError:
            return False

    def __repr__(self) -> str:
        return f"Wordifier(words={len(self.dictionary)})"
    
    def _is_valid_query(self, number_query: str) -> bool:
        # ASCII digits only: str.isdigit() would accept unicode digits
        # (e.g. '٩', '²', '９'), and letters/'_' survive cleaning too.
        # Checked first, mirroring wordifier.js _isValidQuery (#113).
        # Messages keep their historical prefixes and append the
        # cleaned value / offending position (#185), with identical
        # detail format in the JS port.
        for index, char in enumerate(number_query):
            if not ("0" <= char <= "9"):
                raise ValueError(
                    "Number must contain digits only; letters and other "
                    f"non-digit characters are not allowed. (found {char!r} "
                    f"at cleaned position {index + 1} of {number_query!r})")
        if len(number_query) < 3:
            raise ValueError(
                "Number must clean to at least 3 characters to wordify."
                f" (cleaned {number_query!r} has length {len(number_query)})")
        if len(number_query) > MAX_NUMBER_LENGTH:
            raise ValueError(
                f"Number must clean to at most {MAX_NUMBER_LENGTH} "
                "characters to wordify."
                f" (cleaned {number_query!r} has length {len(number_query)})")
        for index in range(2, len(number_query)):
            if number_query[index] in "01":
                raise ValueError(
                    "Digits after the first two cannot contain 0 or 1."
                    f" (found {number_query[index]!r} at cleaned position "
                    f"{index + 1} of {number_query!r})")
        return True

    def all_wordifications(self, number: str, output_case: str = "upper") -> list[str]:
        """
        Returns All wordification
        """
        ensure_str_type(number, "number")
        _validate_output_case(output_case)
        query = remove_non_alpha_numeric(number)
        self._is_valid_query(query)
        result = []
        for i in range(2, len(query)):
            query_to_combinations = query[i:]
            all_combinations = self.find_all_combinations(query_to_combinations)
            words = self.check_words_against_dictionary(all_combinations)
            for word in words:
                ans = query[:i] + word + query[i+len(word):]
                if output_case == "lower":
                    ans = ans.lower()
                result.append(ans)
        return result

    @staticmethod
    def words_to_number(query_string: str, digits_only: bool = False) -> str:
        """
        converts wordified phone number into numeric phone number
        """
        ensure_str_type(query_string, "query_string")
        if not isinstance(digits_only, bool):
            raise TypeError("digits_only must be a boolean.")
        if not query_string:
            raise ValueError("Cannot convert an empty string to a number.")
        result = string_to_number(query_string)
        if digits_only:
            # Opt-in (#189): strip separators/punctuation, keep ASCII
            # digits only. Default preserves them unchanged.
            result = "".join(c for c in result if "0" <= c <= "9")
        return result

    def number_to_words(self, number: str, output_case: str = "upper") -> str:
        """
        Return word with biggest match
        """
        ensure_str_type(number, "number")
        _validate_output_case(output_case)
        query = remove_non_alpha_numeric(number)
        result = ""
        last_word = ""
        self._is_valid_query(query)
        for i in range(2, len(query)):
            query_to_combinations = query[i:]
            all_combinations = self.find_all_combinations(query_to_combinations)
            words = self.check_words_against_dictionary(all_combinations)
            for word in words:
                ans = query[:i] + word + query[i+len(word):]
                if len(word) >= len(last_word):
                    result = ans
                    last_word = word
        if output_case == "lower":
            result = result.lower()
        return result

    def ranked_wordifications(
        self, number: str, limit: int | None = None, min_word_length: int = 1
    ) -> list[str]:
        """
        Return wordifications ranked by matched-word quality (#180).

        Opt-in convenience over all_wordifications(): duplicates are
        removed (first occurrence kept), results shorter than
        ``min_word_length`` matched letters are filtered out, and the
        rest are sorted by matched-word length descending with
        stable generation order as the tiebreak, then truncated to
        ``limit``. This deliberately differs from number_to_words
        tie-breaking (later candidate wins there); the defaults of
        both existing methods are unchanged. Frequency-based ranking
        remains #46's open question — length is the documented
        opt-in criterion here.
        """
        ensure_str_type(number, "number")
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int):
                raise TypeError("limit must be an integer or None.")
            if limit < 1:
                raise ValueError("limit must be a positive integer or None.")
        if isinstance(min_word_length, bool) or not isinstance(min_word_length, int):
            raise TypeError("min_word_length must be an integer.")
        if min_word_length < 1:
            raise ValueError("min_word_length must be a positive integer.")
        unique = list(dict.fromkeys(self.all_wordifications(number)))

        def matched_length(ans: str) -> int:
            match = _LETTER_RUN.search(ans)
            return len(match.group(0)) if match else 0

        ranked = [ans for ans in unique if matched_length(ans) >= min_word_length]
        ranked.sort(key=lambda ans: -matched_length(ans))
        if limit is not None:
            ranked = ranked[:limit]
        return ranked

    def explain_wordification(self, number: str) -> dict[str, Any] | None:
        """
        Explain the best wordification for a number (#183).

        Returns None when no wordification exists (same validation
        errors as number_to_words for invalid input). Otherwise a
        dict describing the number_to_words winner — including its
        later-candidate tie-break — with keys: input (as passed),
        cleaned, prefix (unchanged leading digits), word (matched
        letters), segments (dictionary segmentation of the matched
        word, longest-first), suffix (remaining digits),
        matched_length, and result (the full wordification).
        """
        ensure_str_type(number, "number")
        query = remove_non_alpha_numeric(number)
        self._is_valid_query(query)
        result = ""
        result_word = ""
        result_start = 2
        last_word = ""
        for i in range(2, len(query)):
            query_to_combinations = query[i:]
            all_combinations = self.find_all_combinations(query_to_combinations)
            words = self.check_words_against_dictionary(all_combinations)
            for word in words:
                ans = query[:i] + word + query[i+len(word):]
                if len(word) >= len(last_word):
                    result = ans
                    result_word = word
                    result_start = i
                    last_word = word
        if not result:
            return None
        segments = self.dictionary.segment_words(result_word.lower())
        if segments is None:
            segments = [result_word.lower()]
        return {
            "input": number,
            "cleaned": query,
            "prefix": query[:result_start],
            "word": result_word,
            "segments": segments,
            "suffix": query[result_start + len(result_word):],
            "matched_length": len(result_word),
            "result": result,
        }

    def wordify_many(
        self, numbers: Iterable[str], collect_errors: bool = False
    ) -> list[str | None]:
        """
        Best wordification for each number, in input order (#187).

        Loads nothing itself: reuse one already-loaded instance for
        the whole list instead of reloading the dictionary per
        number. ``numbers`` must be an iterable of phone-number
        strings (a bare string is rejected so a single number is
        not silently treated as many one-character numbers).

        Error policy: with collect_errors=False (default) the first
        invalid item raises its usual TypeError/ValueError and no
        partial list is returned. With collect_errors=True invalid
        items yield None in place and processing continues.

        Cost warning: generation is exponential in cleaned length
        (3^n-4^n combinations per start position). Typical 10-digit
        numbers answer in well under a second; pathological
        13-digit inputs (e.g. all 9s, four letters per digit) took
        ~21s to exhaust on the reference machine — budget timeouts
        for batch jobs accordingly.

        Reuse/thread-safety: after loading, number_to_words /
        all_wordifications / ranked_wordifications / wordify_many
        only read the Trie, so concurrent calls on one instance are
        safe in CPython (GIL) — provided nobody mutates the
        dictionary (add/remove/replace/clear) concurrently. Do not
        mutate from another thread while conversions are running.
        """
        if isinstance(numbers, str) or isinstance(numbers, bytes):
            raise TypeError(
                "numbers must be an iterable of phone-number strings, "
                "not a single string.")
        try:
            iterator = iter(numbers)
        except TypeError:
            raise TypeError(
                "numbers must be an iterable of phone-number strings, "
                f"got {type(numbers).__name__}.") from None
        results: list[str | None] = []
        for number in iterator:
            try:
                results.append(self.number_to_words(number))
            except (TypeError, ValueError):
                if not collect_errors:
                    raise
                results.append(None)
        return results


    def add_words_to_dictionary(
        self, filename: str | Path, normalize_case: bool = False
    ) -> None:
        """
        Add words from file in the dictionary

        ``filename`` may be a str or os.PathLike (#181). A missing
        path whose basename is the bundled dictionary falls back to
        the packaged copy (#112), so the documented relative
        ``data/google_10000_medium.txt`` path also works installed /
        from any cwd; other missing paths re-raise. With
        normalize_case=True (#181) tokens are lowercased before the
        strict a-z validation; default False is unchanged.
        """
        try:
            self.dictionary.add_to_dictionary_from_txt(filename, normalize_case)
        except FileNotFoundError:
            bundled = bundled_data_path("google_10000_medium.txt")
            if Path(filename).name != bundled.name or not bundled.is_file():
                raise
            self.dictionary.add_to_dictionary_from_txt(str(bundled), normalize_case)

    def add_words_from_iterable(
        self, words: Iterable[str], normalize_case: bool = False
    ) -> int:
        """
        Add words from any iterable of strings (#181).

        Thin wrapper over Dictionary.add_words_from_iterable:
        atomic (all validated before any insert), blanks skipped,
        returns the number of NEW unique words added.
        """
        return self.dictionary.add_words_from_iterable(words, normalize_case)

    def clear_dictionary(self) -> None:
        """Remove every loaded word (#181)."""
        self.dictionary.clear()

    def replace_dictionary_from_txt(
        self, filename: str | Path, normalize_case: bool = False
    ) -> None:
        """
        Replace the whole dictionary from a txt file (#181).

        Atomic swap: the new dictionary is fully loaded first, so a
        missing/invalid file raises and leaves the current
        dictionary untouched; on success the old words are gone.
        """
        replacement = Dictionary()
        replacement.add_to_dictionary_from_txt(filename, normalize_case)
        self.dictionary = replacement

    def replace_dictionary_from_iterable(
        self, words: Iterable[str], normalize_case: bool = False
    ) -> None:
        """
        Replace the whole dictionary from an iterable (#181).

        Atomic swap like replace_dictionary_from_txt: validation
        failure leaves the current dictionary untouched.
        """
        replacement = Dictionary()
        replacement.add_words_from_iterable(words, normalize_case)
        self.dictionary = replacement

    def load_bundled_dictionary(self) -> None:
        """
        Load the dictionary txt shipped as package data (#112),
        without any checkout/cwd-relative path.
        """
        self.add_words_to_dictionary(
            str(bundled_data_path("google_10000_medium.txt")))

    def add_single_word_to_dictionary(self, word: str) -> None:
        """
        Add single word in the dictionary
        """
        self.dictionary.add_single_word(word)

    def remove_single_word_from_dictionary(self, word: str) -> bool:
        """
        Remove single word from the dictionary (#188 blocklist).

        Returns True if the word was present (and is now excluded
        from search/wordification), False if absent. Same TypeError/
        ValueError validation as add_single_word_to_dictionary, with
        no state mutation on rejection.
        """
        return self.dictionary.remove_single_word(word)

    def check_words_against_dictionary(
        self, all_combinations: Iterable[str]
    ) -> list[str]:
        """
        Return all the combinations which are present in a Number
        """
        found_words = []
        for combination in all_combinations:
            query = combination.lower()
            is_present = self.dictionary.search_multi_words(query)
            if is_present:
                found_words.append(combination)
        return found_words

    @staticmethod
    def find_all_combinations(query_number: str) -> list[str]:
        """
        From the query number, find all the combinations of words possible
        """
        if not query_number:
            raise ValueError("Cannot find combinations for an empty number.")
        all_combinations = []
        ans = find_number_to_character_mapping(query_number[0])
        if ans is None:
            raise ValueError(
                "Number must contain digits only; letters and other "
                "non-digit characters are not allowed.")
        curr_ans = []
        for iterator in range(1, len(query_number)):
            num = query_number[iterator]
            chars = find_number_to_character_mapping(num)
            if chars is None:
                raise ValueError(
                    "Number must contain digits only; letters and other "
                    "non-digit characters are not allowed.")
            for each_ans in ans:
                for char in chars:
                    curr_ans.append(each_ans + str(char))
                    all_combinations.append(each_ans + str(char))
            ans = curr_ans
            curr_ans = []
        return all_combinations
