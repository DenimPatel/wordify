"""Opt-in output presentation controls (#189), mirroring parity.mjs."""
import pytest

from algorithm.wordifier import Wordifier


def test_defaults_byte_identical():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
    assert wordifier.number_to_words("9878724665", output_case="upper") == "9878SCHOOL"
    assert wordifier.all_wordifications("9878724665") == [
        "98STRAIN65", "987TRAIN65", "9878SCHOOL"]
    assert Wordifier.words_to_number("18-SUPPORT") == "18-7877678"


def test_lower_case_outputs():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.number_to_words("9878724665", output_case="lower") == "9878school"
    assert wordifier.all_wordifications("9878724665", output_case="lower") == [
        "98strain65", "987train65", "9878school"]
    assert wordifier.number_to_words("2222222", output_case="lower") == ""


def test_invalid_output_case_rejected():
    wordifier = Wordifier.with_bundled_dictionary()
    for call in (wordifier.number_to_words, wordifier.all_wordifications):
        with pytest.raises(ValueError, match="Invalid output_case 'mixed'"):
            call("9878724665", output_case="mixed")


def test_digits_only_conversion():
    assert Wordifier.words_to_number("18-SUPPORT", digits_only=True) == "187877678"
    assert Wordifier.words_to_number("(987) SCHOOL", digits_only=True) == "987724665"
    assert Wordifier.words_to_number("9878SCHOOL", digits_only=True) == "9878724665"


def test_digits_only_validation():
    with pytest.raises(TypeError, match="digits_only must be a boolean"):
        Wordifier.words_to_number("55PIZZA", digits_only="yes")
    with pytest.raises(TypeError, match="digits_only must be a boolean"):
        Wordifier.words_to_number("55PIZZA", digits_only=1)
    with pytest.raises(ValueError, match="empty"):
        Wordifier.words_to_number("", digits_only=True)
