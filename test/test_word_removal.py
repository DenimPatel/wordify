"""Word removal/blocklist (#188), mirroring test-js/parity.mjs."""
import pytest

from algorithm.dictionary import Dictionary
from algorithm.trie import Trie
from algorithm.wordifier import Wordifier


def test_trie_remove_present_and_prefix_preserved():
    trie = Trie()
    for word in ("car", "card", "cat", "dog"):
        trie.insert(word)
    assert trie.remove("car") is True
    assert trie.search("car") is False
    assert trie.search("card") is True
    assert trie.search_multi_words("card") is True
    assert trie.search_multi_words("car") is False


def test_trie_remove_absent_and_prefix_word():
    trie = Trie()
    trie.insert("card")
    assert trie.remove("car") is False  # prefix path exists, not a word
    assert trie.remove("dog") is False  # missing path
    assert trie.search("card") is True  # unchanged


def test_trie_remove_readd_cycle():
    trie = Trie()
    trie.insert("car")
    assert trie.remove("car") is True
    trie.insert("car")
    assert trie.search("car") is True


def test_trie_remove_validation_no_mutation():
    trie = Trie()
    trie.insert("car")
    with pytest.raises(TypeError):
        trie.remove(5)
    with pytest.raises(ValueError, match="empty"):
        trie.remove("")
    with pytest.raises(ValueError, match="Invalid character"):
        trie.remove("ab`")
    with pytest.raises(ValueError, match="Invalid character"):
        trie.remove("Car")
    assert trie.search("car") is True


def test_dictionary_remove_counts_unique_only():
    dictionary = Dictionary()
    dictionary.add_single_word("car")
    dictionary.add_single_word("card")
    assert len(dictionary) == 2
    assert dictionary.remove_single_word("car") is True
    assert len(dictionary) == 1
    assert dictionary.remove_single_word("car") is False
    assert len(dictionary) == 1
    assert dictionary.search_multi_words("card") is True


def test_dictionary_remove_validation():
    dictionary = Dictionary()
    dictionary.add_single_word("car")
    with pytest.raises(TypeError):
        dictionary.remove_single_word(None)
    with pytest.raises(ValueError, match="empty"):
        dictionary.remove_single_word("")
    with pytest.raises(ValueError, match="Invalid dictionary word|Invalid character"):
        dictionary.remove_single_word("BAD")
    assert len(dictionary) == 1
    assert dictionary.search("car") is True


def test_wordifier_blocklist_changes_best_match():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
    assert wordifier.remove_single_word_from_dictionary("school") is True
    assert wordifier.number_to_words("9878724665") == "98STRAIN65"
    assert wordifier.remove_single_word_from_dictionary("school") is False
    wordifier.add_single_word_to_dictionary("school")
    assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
