"""Opt-in ranked wordifications (#180), mirroring parity.mjs."""
import pytest

from algorithm.wordifier import Wordifier


def test_ranked_stable_tiebreak_generation_order():
    wordifier = Wordifier.with_bundled_dictionary()
    # Generation: STRAIN(6), TRAIN(5), SCHOOL(6). Stable length sort
    # keeps STRAIN before SCHOOL on the 6-letter tie (unlike
    # number_to_words' later-wins, which stays unchanged).
    assert wordifier.ranked_wordifications("9878724665") == [
        "98STRAIN65", "9878SCHOOL", "987TRAIN65"]


def test_ranked_limit_and_min_word_length():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.ranked_wordifications("9878724665", limit=2) == [
        "98STRAIN65", "9878SCHOOL"]
    assert wordifier.ranked_wordifications("9878724665", min_word_length=6) == [
        "98STRAIN65", "9878SCHOOL"]
    assert wordifier.ranked_wordifications("9878724665", min_word_length=7) == []
    assert wordifier.ranked_wordifications("2222222") == []


def test_ranked_defaults_unchanged():
    wordifier = Wordifier.with_bundled_dictionary()
    assert wordifier.number_to_words("9878724665") == "9878SCHOOL"
    assert wordifier.all_wordifications("9878724665") == [
        "98STRAIN65", "987TRAIN65", "9878SCHOOL"]


def test_ranked_validation():
    wordifier = Wordifier.with_bundled_dictionary()
    with pytest.raises(TypeError):
        wordifier.ranked_wordifications("9878724665", limit="2")
    with pytest.raises(TypeError):
        wordifier.ranked_wordifications("9878724665", limit=True)
    with pytest.raises(ValueError, match="limit must be a positive integer"):
        wordifier.ranked_wordifications("9878724665", limit=0)
    with pytest.raises(TypeError):
        wordifier.ranked_wordifications("9878724665", min_word_length=1.5)
    with pytest.raises(ValueError, match="min_word_length must be a positive integer"):
        wordifier.ranked_wordifications("9878724665", min_word_length=0)
    with pytest.raises(TypeError):
        wordifier.ranked_wordifications(9878724665)
