"""Native dictionary inputs: PathLike, iterables, normalize, replace (#181)."""
from pathlib import Path

import pytest

from algorithm.dictionary import Dictionary
from algorithm.wordifier import Wordifier


def test_txt_loader_accepts_pathlike(tmp_path):
    path = tmp_path / "words.txt"
    path.write_text("school\ntrain\n", encoding="utf-8")
    dictionary = Dictionary()
    dictionary.add_to_dictionary_from_txt(Path(path))
    assert len(dictionary) == 2
    assert dictionary.search("school") is True


def test_iterable_loads_and_counts_added():
    wordifier = Wordifier()
    added = wordifier.add_words_from_iterable(["school", "train", "school", ""])
    assert added == 2
    assert len(wordifier.dictionary) == 2
    assert wordifier.add_words_from_iterable(["school"]) == 0


def test_iterable_accepts_generator_and_strips():
    dictionary = Dictionary()
    added = dictionary.add_words_from_iterable(w for w in [" pizza ", " ", "train"])
    assert added == 2
    assert dictionary.search("pizza") is True


def test_iterable_strict_uppercase_atomic():
    dictionary = Dictionary()
    dictionary.add_single_word("train")
    with pytest.raises(ValueError, match="Invalid dictionary word 'School'"):
        dictionary.add_words_from_iterable(["pizza", "School"])
    assert len(dictionary) == 1
    assert dictionary.search("pizza") is False


def test_iterable_normalize_case():
    dictionary = Dictionary()
    assert dictionary.add_words_from_iterable(["School", "TRAIN"], normalize_case=True) == 2
    assert dictionary.search("school") is True
    assert dictionary.search("train") is True


def test_txt_normalize_case(tmp_path):
    path = tmp_path / "words.txt"
    path.write_text("School\n", encoding="utf-8")
    dictionary = Dictionary()
    with pytest.raises(ValueError):
        dictionary.add_to_dictionary_from_txt(path)
    dictionary.add_to_dictionary_from_txt(path, normalize_case=True)
    assert dictionary.search("school") is True


def test_iterable_type_validation():
    dictionary = Dictionary()
    with pytest.raises(TypeError, match="not a single string"):
        dictionary.add_words_from_iterable("school")
    with pytest.raises(TypeError, match="iterable of strings"):
        dictionary.add_words_from_iterable(42)
    with pytest.raises(TypeError, match=r"words\[1\] must be str, got int"):
        dictionary.add_words_from_iterable(["school", 7])
    with pytest.raises(TypeError):
        dictionary.add_words_from_iterable(None)
    assert len(dictionary) == 0


def test_clear_dictionary():
    wordifier = Wordifier.with_bundled_dictionary()
    assert len(wordifier.dictionary) == 5459
    wordifier.clear_dictionary()
    assert len(wordifier.dictionary) == 0
    assert wordifier.number_to_words("9878724665") == ""


def test_replace_from_iterable_atomic(tmp_path):
    wordifier = Wordifier()
    wordifier.add_words_from_iterable(["school", "pizza"])
    wordifier.replace_dictionary_from_iterable(["train"])
    assert len(wordifier.dictionary) == 1
    assert wordifier.dictionary.search("train") is True
    assert wordifier.dictionary.search("school") is False
    with pytest.raises(ValueError):
        wordifier.replace_dictionary_from_iterable(["BAD"])
    # Failure leaves the previous dictionary untouched.
    assert wordifier.dictionary.search("train") is True


def test_replace_from_txt_atomic(tmp_path):
    good = tmp_path / "good.txt"
    good.write_text("pizza\n", encoding="utf-8")
    bad = tmp_path / "bad.txt"
    bad.write_text("BAD\n", encoding="utf-8")
    wordifier = Wordifier()
    wordifier.add_words_from_iterable(["school"])
    wordifier.replace_dictionary_from_txt(good)
    assert wordifier.dictionary.search("pizza") is True
    assert wordifier.dictionary.search("school") is False
    with pytest.raises(ValueError):
        wordifier.replace_dictionary_from_txt(bad)
    assert wordifier.dictionary.search("pizza") is True
    with pytest.raises(FileNotFoundError):
        wordifier.replace_dictionary_from_txt(tmp_path / "missing.txt")
    assert wordifier.dictionary.search("pizza") is True
