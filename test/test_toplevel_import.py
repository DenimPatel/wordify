"""Top-level package re-exports (#177)."""
import algorithm
from algorithm import MAX_NUMBER_LENGTH, Wordifier
from algorithm.wordifier import Wordifier as DeepWordifier


def test_toplevel_import_aliases_deep_import():
    assert Wordifier is DeepWordifier
    assert MAX_NUMBER_LENGTH == 13
    assert algorithm.__all__ == ["MAX_NUMBER_LENGTH", "Wordifier", "__version__"]


def test_toplevel_wordifier_converts():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
