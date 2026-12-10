"""Many-number batch convenience (#187)."""
import pytest

from algorithm.wordifier import Wordifier


def test_wordify_many_order_and_values():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.wordify_many(["9878724665", "5574992", "2222222"]) == [
        "9878SCHOOL", "55PIZZA", ""]


def test_wordify_many_accepts_generator():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.wordify_many(iter(["5574992"])) == ["55PIZZA"]


def test_wordify_many_fail_fast_by_default():
    wordifier = Wordifier.with_bundled_dictionary()
    with pytest.raises(ValueError, match="cannot contain 0 or 1"):
        wordifier.wordify_many(["9878724665", "5550100", "5574992"])


def test_wordify_many_collect_errors():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.wordify_many(
        ["9878724665", "5550100", 42, "5574992"], collect_errors=True
    ) == ["9878SCHOOL", None, None, "55PIZZA"]


def test_wordify_many_rejects_bare_string_and_non_iterable():
    wordifier = Wordifier.with_bundled_dictionary()
    with pytest.raises(TypeError, match="not a single string"):
        wordifier.wordify_many("9878724665")
    with pytest.raises(TypeError, match="iterable of phone-number strings"):
        wordifier.wordify_many(9878724665)
    with pytest.raises(TypeError):
        wordifier.wordify_many(None)


def test_wordify_many_empty():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.wordify_many([]) == []
