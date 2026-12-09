"""
Test the wordifier methods
"""
import pytest
from algorithm.wordifier import Wordifier

@pytest.fixture
def ready_wordifier():
    """
    Return wordifier intance
    """
    wordifier = Wordifier()
    wordifier.add_words_to_dictionary("data/google_10000_medium.txt")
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
