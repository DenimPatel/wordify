"""Clearer validation/dictionary errors (#185), mirroring parity.mjs."""
import pytest

from algorithm.dictionary import Dictionary
from algorithm.wordifier import Wordifier


def test_short_number_names_cleaned_value_and_length():
    wordifier = Wordifier.with_bundled_dictionary()
    with pytest.raises(ValueError, match=r"at least 3 characters.*\(cleaned '98' has length 2\)"):
        wordifier.number_to_words("98")


def test_long_number_names_cleaned_value_and_length():
    wordifier = Wordifier.with_bundled_dictionary()
    with pytest.raises(ValueError, match=r"at most 13 characters.*has length 14"):
        wordifier.number_to_words("98787246651234")


def test_zero_one_names_offending_character_and_position():
    wordifier = Wordifier.with_bundled_dictionary()
    with pytest.raises(
        ValueError,
        match=r"cannot contain 0 or 1\..*\(found '1' at cleaned position 4 of '9871054665'\)",
    ):
        wordifier.number_to_words("9871054665")


def test_non_digit_names_offending_character_and_position():
    wordifier = Wordifier.with_bundled_dictionary()
    with pytest.raises(
        ValueError,
        match=r"digits only.*\(found 'a' at cleaned position 3 of '98a72'\)",
    ):
        wordifier.number_to_words("98a72")


def test_missing_dictionary_file_names_path_and_hint(tmp_path):
    missing = tmp_path / "nope-missing.txt"
    with pytest.raises(
        FileNotFoundError,
        match=r"Dictionary file not found:.*nope-missing\.txt.*load_bundled_dictionary",
    ):
        Dictionary().add_to_dictionary_from_txt(str(missing))


def test_invalid_token_names_token_and_hint(tmp_path):
    dictionary_file = tmp_path / "words.txt"
    dictionary_file.write_text("school\nBAD\n", encoding="utf-8")
    with pytest.raises(
        ValueError,
        match=r"Invalid dictionary word 'BAD':.*load_bundled_dictionary",
    ):
        Dictionary().add_to_dictionary_from_txt(str(dictionary_file))


def test_canonical_success_unchanged():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
