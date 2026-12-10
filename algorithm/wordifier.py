"""
Module provides Wordifier with main functionality:
    wordify number a given phone number
    all possible wordification of given phone number
    convert wordified number to phone number
"""
from pathlib import Path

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


def _validate_output_case(output_case):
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
    def __init__(self):
        self.dictionary = Dictionary()

    @classmethod
    def with_bundled_dictionary(cls):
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
    
    def _is_valid_query(self, number_query):
        # ASCII digits only: str.isdigit() would accept unicode digits
        # (e.g. '٩', '²', '９'), and letters/'_' survive cleaning too.
        # Checked first, mirroring wordifier.js _isValidQuery (#113).
        if any(not ("0" <= char <= "9") for char in number_query):
            raise ValueError(
                "Number must contain digits only; letters and other "
                "non-digit characters are not allowed.")
        if len(number_query) < 3:
            raise ValueError(
                "Number must clean to at least 3 characters to wordify.")
        if len(number_query) > MAX_NUMBER_LENGTH:
            raise ValueError(
                f"Number must clean to at most {MAX_NUMBER_LENGTH} "
                "characters to wordify.")
        number_query = number_query[2:]
        if "0" in number_query or "1" in number_query:
            raise ValueError(
                "Digits after the first two cannot contain 0 or 1.")
        return True

    def all_wordifications(self, number, output_case="upper"):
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
    def words_to_number(query_string, digits_only=False):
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

    def number_to_words(self, number, output_case="upper"):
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


    def add_words_to_dictionary(self, filename):
        """
        Add words from file in the dictionary

        A missing path whose basename is the bundled dictionary
        falls back to the packaged copy (#112), so the documented
        relative ``data/google_10000_medium.txt`` path also works
        installed / from any cwd; other missing paths re-raise.
        """
        try:
            self.dictionary.add_to_dictionary_from_txt(filename)
        except FileNotFoundError:
            bundled = bundled_data_path("google_10000_medium.txt")
            if Path(filename).name != bundled.name or not bundled.is_file():
                raise
            self.dictionary.add_to_dictionary_from_txt(str(bundled))

    def load_bundled_dictionary(self):
        """
        Load the dictionary txt shipped as package data (#112),
        without any checkout/cwd-relative path.
        """
        self.add_words_to_dictionary(
            str(bundled_data_path("google_10000_medium.txt")))

    def add_single_word_to_dictionary(self, word):
        """
        Add single word in the dictionary
        """
        self.dictionary.add_single_word(word)

    def remove_single_word_from_dictionary(self, word):
        """
        Remove single word from the dictionary (#188 blocklist).

        Returns True if the word was present (and is now excluded
        from search/wordification), False if absent. Same TypeError/
        ValueError validation as add_single_word_to_dictionary, with
        no state mutation on rejection.
        """
        return self.dictionary.remove_single_word(word)

    def check_words_against_dictionary(self, all_combinations):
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
    def find_all_combinations(query_number):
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
