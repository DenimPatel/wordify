"""One-call bundled-dictionary factory (#176)."""
from algorithm.wordifier import Wordifier


def test_factory_returns_ready_instance():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
    assert Wordifier.words_to_number("9878SCHOOL") == "9878724665"


def test_default_constructor_stays_empty():
    # Plain constructor keeps its incremental-build default: no
    # dictionary loaded, so valid numbers find no match (not an error).
    wordifier = Wordifier()
    assert wordifier.number_to_words("9878724665") == ""


def test_factory_preserves_subclass():
    class SubWordifier(Wordifier):
        pass

    assert isinstance(SubWordifier.with_bundled_dictionary(), SubWordifier)
