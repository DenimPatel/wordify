"""
Test the wordifier methods
"""
import time
from pathlib import Path

import pytest
from algorithm.wordifier import MAX_NUMBER_LENGTH, Wordifier

DICTIONARY_TXT = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "google_10000_medium.txt"
)

@pytest.fixture
def ready_wordifier():
    """
    Return wordifier intance
    """
    wordifier = Wordifier()
    wordifier.add_words_to_dictionary(str(DICTIONARY_TXT))
    return wordifier

class TestWordifier:
    """
    Test wordifier methods
    """
    @staticmethod
    def test_wordifier_words_to_numbers(ready_wordifier):
        """
        Test method: words to numbers
        """
        assert ready_wordifier.words_to_number("HELLO") == "43556"
        assert ready_wordifier.words_to_number("hello") == "43556"
        assert ready_wordifier.words_to_number("painterhothot") == "7246837468468"
        assert ready_wordifier.words_to_number("18-SUPPORT") == "18-7877678"

    @staticmethod
    def test_wordifier_words_to_numbers_2(ready_wordifier):
        """
        Test method: words to numbers with numerals and special characters
        """
        assert ready_wordifier.words_to_number("803-308-hello") == "803-308-43556"
        assert ready_wordifier.words_to_number("803-308-HELLO") == "803-308-43556"

    @staticmethod
    def test_wordifier_all_wordification1(ready_wordifier):
        """
        Test method: check atleast one response is there for known wodified query
        """
        query = ready_wordifier.words_to_number("18SOFTWARE")
        response = ready_wordifier.all_wordifications(query)
        assert len(response) >= 1

    @staticmethod
    def test_wordifier_all_wordification2(ready_wordifier):
        """
        Test method: all wordification: check known answer is present
        """
        query = ready_wordifier.words_to_number("38SOFTWARE")
        response = ready_wordifier.all_wordifications(query)
        assert len(response) >= 1
        assert "38SOFTWARE" in response

    @staticmethod
    def test_wordifier_all_wordification3(ready_wordifier):
        """
        Test method: all wordification: check known answer is present
        """
        query = ready_wordifier.words_to_number("99-PRODUCTS")
        response = ready_wordifier.all_wordifications(query)
        assert len(response) >= 1
        assert "99PRODUCTS" in response

    @staticmethod
    def test_wordifier_all_wordification3a(ready_wordifier):
        """
        Test method: all wordification: check known answer is present
        """
        query = ready_wordifier.words_to_number("983SCHOOL9")
        response = ready_wordifier.all_wordifications(query)
        assert len(response) >= 1
        assert "983SCHOOL9" in response

    @staticmethod
    def test_wordifier_all_wordification4(ready_wordifier):
        """
        Test method: all wordification: check all answer has correct phone number
        """
        query = ready_wordifier.words_to_number("18PAINTSAINT")
        response = ready_wordifier.all_wordifications(query)
        assert len(response) >= 1
        for each in response:
            assert ready_wordifier.words_to_number(each) == query

    @staticmethod
    def test_wordifier_number_to_words(ready_wordifier):
        """
        Test method: Number to words: Check wordification is correct
        """
        query = ready_wordifier.words_to_number("987SPECIAL")
        response = ready_wordifier.number_to_words(query)
        assert len(response) >= 1
        assert ready_wordifier.words_to_number(response) == query

    @staticmethod
    def test_wordifier_number_to_words_no_solution(ready_wordifier):
        """
        Test method: Number to words: Check invalid input
        """
        with pytest.raises(ValueError):
            query = "803-308-9336"
            ready_wordifier.number_to_words(query)

    @staticmethod
    def test_wordifier_all_wordification_no_solution(ready_wordifier):
        """
        Test method: Number to words: Check invalid input
        """
        with pytest.raises(ValueError):
            query = "803-308-9336"
            ready_wordifier.all_wordifications(query)

    @staticmethod
    def test_short_number_inputs_raise_value_error(ready_wordifier):
        """
        Inputs cleaning to fewer than 3 chars must raise ValueError,
        never silent ''/[] (issue #70 criterion 1).
        """
        for bad in ("", "1", "12", "ab", "---", "(12)"):
            with pytest.raises(ValueError):
                ready_wordifier.number_to_words(bad)
            with pytest.raises(ValueError):
                ready_wordifier.all_wordifications(bad)

    @staticmethod
    def test_legitimate_no_match_still_returns_empty(ready_wordifier):
        """
        A valid-length number with no dictionary word still
        returns ''/[] (issue #70 criterion 3).
        """
        assert ready_wordifier.number_to_words("2222") == ""
        assert ready_wordifier.all_wordifications("2222") == []

    @staticmethod
    def test_words_to_number_empty_raises(ready_wordifier):
        """
        Defined policy (issue #70 criterion 2): empty input is
        invalid in both ports and raises (ValueError here,
        WordifierError in JS) instead of silently returning ''.
        Short non-empty input still converts.
        """
        with pytest.raises(ValueError):
            ready_wordifier.words_to_number("")
        assert ready_wordifier.words_to_number("A") == "2"

    @staticmethod
    def test_find_all_combinations_empty_raises_value_error():
        """
        Empty input raises ValueError, never IndexError (#70).
        """
        with pytest.raises(ValueError):
            Wordifier.find_all_combinations("")

    @staticmethod
    def test_max_length_at_limit_input_works(ready_wordifier):
        """
        At-limit cleaned input (13 chars, the longest existing
        corpus length) still wordifies; over-limit punctuation
        that cleans to the limit also works (#73 criterion 2).
        """
        assert MAX_NUMBER_LENGTH == 13
        at_limit = "7246837468468"
        assert len(at_limit) == MAX_NUMBER_LENGTH
        response = ready_wordifier.number_to_words(at_limit)
        assert response
        assert ready_wordifier.words_to_number(response) == at_limit

    @staticmethod
    def test_max_length_over_limit_raises_quickly(ready_wordifier):
        """
        Cleaned input over MAX_NUMBER_LENGTH raises ValueError
        stating the limit, in well under a second, for both
        methods (#73 criteria 1-2), coherent with the <3 guard
        from #70 in the same _is_valid_query check.
        """
        over_limit = [
            "9" * 100,
            "2" * (MAX_NUMBER_LENGTH + 1),
            "9" * 7 + "-" + "9" * 7,
        ]
        for bad in over_limit:
            start = time.monotonic()
            with pytest.raises(ValueError,
                               match=str(MAX_NUMBER_LENGTH)):
                ready_wordifier.number_to_words(bad)
            with pytest.raises(ValueError,
                               match=str(MAX_NUMBER_LENGTH)):
                ready_wordifier.all_wordifications(bad)
            assert time.monotonic() - start < 1.0

    @staticmethod
    def test_wordifier_all_wordification_9878724665_exact(ready_wordifier):
        """
        Exact list for 9878724665 (issue #62 criterion 2): guards
        against additions/removals/reordering that len>=1 would miss.
        The 38SOFTWARE membership assertion above is kept unchanged.
        number_to_words also picks 9878SCHOOL: TRAIN (shorter than
        STRAIN) is skipped and SCHOOL wins the length tie with
        STRAIN, covering the shorter-word branch in wordifier.py.
        """
        assert ready_wordifier.all_wordifications("9878724665") == [
            "98STRAIN65", "987TRAIN65", "9878SCHOOL",
        ]
        assert ready_wordifier.number_to_words("9878724665") == "9878SCHOOL"

    @staticmethod
    def test_non_string_inputs_raise_type_error(ready_wordifier):
        """
        Non-str inputs raise TypeError naming str (#71 criterion 1),
        before any re/file work. Type checks run before the #70/#73
        ValueError checks, so None is TypeError (not the #70 empty
        ValueError) while '' stays ValueError there; str inputs are
        unchanged (covered throughout this class).
        """
        for bad in (None, 123, [9], b"9878724665"):
            with pytest.raises(TypeError, match="must be str"):
                ready_wordifier.number_to_words(bad)
            with pytest.raises(TypeError, match="must be str"):
                ready_wordifier.all_wordifications(bad)
            with pytest.raises(TypeError, match="must be str"):
                ready_wordifier.words_to_number(bad)
        with pytest.raises(ValueError):
            ready_wordifier.words_to_number("")

    @staticmethod
    def test_non_digit_inputs_raise_value_error_mentioning_digits(ready_wordifier):
        """
        Cleaned inputs with any non-ASCII-digit char raise ValueError
        mentioning digits in both methods (#113): no raw TypeError from
        a None mapping and no silent ''/[] (including 3-char 'abc').
        Unicode digits must not pass str.isdigit()-style checks.
        """
        bad_inputs = (
            "abcdefgh", "HELLO24", "987872466X", "987_872_4665",
            "²³4567", "٩٨٧٨٧٢٤٦٦٥", "９８７８７２４６６５", "abc",
        )
        for bad in bad_inputs:
            with pytest.raises(ValueError, match="digits"):
                ready_wordifier.number_to_words(bad)
            with pytest.raises(ValueError, match="digits"):
                ready_wordifier.all_wordifications(bad)

    @staticmethod
    def test_punctuated_valid_number_unchanged(ready_wordifier):
        """
        Punctuation stripped by cleaning still wordifies exactly as
        the unpunctuated number (#113 criterion 3).
        """
        assert ready_wordifier.number_to_words("(987) 872-4665") == \
            "9878SCHOOL"
        assert ready_wordifier.all_wordifications("(987) 872-4665") == [
            "98STRAIN65", "987TRAIN65", "9878SCHOOL",
        ]

    @staticmethod
    def test_non_ascii_punctuation_whitespace_stripped_like_python(
        ready_wordifier,
    ):
        """
        Non-ASCII punctuation/whitespace stripped by Python's \\W
        cleaning (en-dash, em-dash+NBSP, fullwidth hyphen, ZWSP)
        wordifies in both ports (#139 criterion 1); kept-class
        inputs (non-ASCII letter, fullwidth digits, '_') still
        raise the digits-only error (#139 criterion 2 / #113).
        """
        formatted_variants = (
            "987\u2013872\u20134665",
            "(987)\u2014\u00a0872\u20144665",
            "987\uff0d872\uff0d4665",
            "987\u200b872\u200b4665",
        )
        for formatted in formatted_variants:
            assert ready_wordifier.number_to_words(formatted) == \
                "9878SCHOOL"
            assert ready_wordifier.all_wordifications(formatted) == [
                "98STRAIN65", "987TRAIN65", "9878SCHOOL",
            ]
        for bad in (
            "café", "987872466é",
            "９８７８７２４６６５", "987_872_4665",
        ):
            with pytest.raises(ValueError, match="digits"):
                ready_wordifier.number_to_words(bad)
            with pytest.raises(ValueError, match="digits"):
                ready_wordifier.all_wordifications(bad)

    @staticmethod
    def test_find_all_combinations_non_digit_raises_value_error():
        """
        Direct find_all_combinations calls raise ValueError mentioning
        digits instead of leaking TypeError on a None mapping (#113).
        """
        for bad in ("ab", "80", "8X", "X"):
            with pytest.raises(ValueError, match="digits"):
                Wordifier.find_all_combinations(bad)

    @staticmethod
    def test_words_to_number_non_ascii_letters_raise_value_error(
        ready_wordifier,
    ):
        """
        Non-ASCII letters are rejected with ValueError naming the
        unsupported character (#69): no raw KeyError (Python) and
        no silent pass-through like '223é' (JS wordsToNumber).
        ASCII behaviour is unchanged (HELLO/18-SUPPORT/
        803-308-hello covered above and re-checked here).
        """
        cases = (("café", "é"), ("É", "É"), ("naïve", "ï"))
        for bad, char in cases:
            with pytest.raises(ValueError, match="Unsupported") as exc:
                ready_wordifier.words_to_number(bad)
            assert char in str(exc.value)
            assert not isinstance(exc.value, KeyError)
        assert ready_wordifier.words_to_number("HELLO") == "43556"
        assert ready_wordifier.words_to_number(
            "18-SUPPORT") == "18-7877678"
        assert ready_wordifier.words_to_number(
            "803-308-hello") == "803-308-43556"

    @staticmethod
    def test_add_single_word_to_dictionary_pizza_round_trip():
        """
        add_single_word_to_dictionary("pizza") makes 5574992
        wordify to 55PIZZA and back (issue #62 criterion 3);
        covers the add_single_word_to_dictionary body in
        algorithm/wordifier.py (uncovered line per #60/#62).
        """
        wordifier = Wordifier()
        wordifier.add_single_word_to_dictionary("pizza")
        assert wordifier.number_to_words("5574992") == "55PIZZA"
        assert wordifier.all_wordifications("5574992") == ["55PIZZA"]
        assert wordifier.words_to_number("55PIZZA") == "5574992"
        assert wordifier.words_to_number(
            wordifier.number_to_words("5574992")) == "5574992"
