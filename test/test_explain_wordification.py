"""Explainable wordification metadata (#183), mirroring parity.mjs."""
import pytest

from algorithm.trie import Trie
from algorithm.wordifier import Wordifier


def test_segment_words_longest_first_deterministic():
    trie = Trie()
    for word in ("a", "ab", "bc", "c"):
        trie.insert(word)
    assert trie.segment_words("abc") == ["ab", "c"]
    assert trie.segment_words("abcd") is None
    assert trie.segment_words("") is None


def test_segment_words_prefers_whole_word():
    trie = Trie()
    for word in ("car", "pet", "carpet"):
        trie.insert(word)
    assert trie.segment_words("carpet") == ["carpet"]


def test_explain_canonical_tie_winner():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.explain_wordification("9878724665") == {
        "input": "9878724665",
        "cleaned": "9878724665",
        "prefix": "9878",
        "word": "SCHOOL",
        "segments": ["school"],
        "suffix": "",
        "matched_length": 6,
        "result": "9878SCHOOL",
    }


def test_explain_multi_word_segmentation():
    wordifier = Wordifier.with_bundled_dictionary()
    explained = wordifier.explain_wordification("9887246724665")
    assert explained["prefix"] == "98"
    assert explained["word"] == "TRAINSCHOOL"
    assert explained["segments"] == ["train", "school"]
    assert explained["matched_length"] == 11
    assert explained["result"] == "98TRAINSCHOOL"


def test_explain_formatted_input_and_no_match():
    wordifier = Wordifier.with_bundled_dictionary()
    explained = wordifier.explain_wordification("(987) 872-4665")
    assert explained["input"] == "(987) 872-4665"
    assert explained["cleaned"] == "9878724665"
    assert explained["result"] == "9878SCHOOL"
    assert wordifier.explain_wordification("2222222") is None


def test_explain_validation_matches_number_to_words():
    wordifier = Wordifier.with_bundled_dictionary()
    with pytest.raises(ValueError, match="cannot contain 0 or 1"):
        wordifier.explain_wordification("5550100")
    with pytest.raises(TypeError):
        wordifier.explain_wordification(9878724665)


def test_default_apis_unchanged():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
    assert wordifier.all_wordifications("9878724665") == [
        "98STRAIN65", "987TRAIN65", "9878SCHOOL"]
