"""Wordifier introspection (#190): len/repr/contains/version/all."""
import algorithm
from algorithm.wordifier import Wordifier


def test_empty_instance_state():
    wordifier = Wordifier()
    assert len(wordifier) == 0
    assert wordifier.word_count == 0
    assert wordifier.is_dictionary_loaded is False
    assert repr(wordifier) == "Wordifier(words=0)"


def test_loaded_instance_state():
    wordifier = Wordifier.with_bundled_dictionary()
    assert len(wordifier) == 5459
    assert wordifier.word_count == 5459
    assert wordifier.is_dictionary_loaded is True
    assert repr(wordifier) == "Wordifier(words=5459)"


def test_contains_valid_words():
    wordifier = Wordifier.with_bundled_dictionary()
    assert "school" in wordifier
    assert "zzqqx" not in wordifier


def test_contains_is_total_predicate():
    # Invalid probes answer False instead of raising (#190 decision).
    wordifier = Wordifier.with_bundled_dictionary()
    assert (5 in wordifier) is False
    assert (None in wordifier) is False
    assert ("" in wordifier) is False
    assert ("SCHOOL" in wordifier) is False
    assert ("café" in wordifier) is False
    assert ("ab`" in wordifier) is False


def test_version_surfaces_agree():
    assert isinstance(algorithm.__version__, str) and algorithm.__version__
    assert Wordifier.__version__ == algorithm.__version__
    from algorithm.wordifier import __version__ as module_version

    assert module_version == algorithm.__version__
