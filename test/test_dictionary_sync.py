"""Sync check between the Python and JS dictionaries.

Python reads ``data/google_10000_medium.txt`` and the web demo
fetches ``data/words.json``. The two files must contain exactly the
same lowercase words in the same order, with no duplicates on
either side, so the ports cannot drift silently (issues #105, #217).
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TXT_PATH = ROOT / "data" / "google_10000_medium.txt"
JSON_PATH = ROOT / "data" / "words.json"
WORD_RE = re.compile(r"[a-z]+")


def assert_dictionaries_in_sync(txt_path, json_path):
    """Assert txt and words.json hold the same words in the same order."""
    txt_words = Path(txt_path).read_text(encoding="utf-8").splitlines()
    json_words = json.loads(Path(json_path).read_text(encoding="utf-8"))

    assert isinstance(json_words, list), "words.json must be a JSON array"

    for label, words in (("txt", txt_words), ("json", json_words)):
        assert len(words) == len(set(words)), f"duplicate words in {label}"
        invalid = [
            word for word in words
            if not isinstance(word, str) or WORD_RE.fullmatch(word) is None
        ]
        assert not invalid, f"non ^[a-z]+$ words in {label}: {invalid[:10]!r}"

    assert len(txt_words) == len(json_words), (
        f"word counts differ: txt={len(txt_words)} json={len(json_words)}"
    )
    txt_set, json_set = set(txt_words), set(json_words)
    assert txt_set == json_set, (
        "txt/json word sets differ; "
        f"only in txt: {sorted(txt_set - json_set)[:10]!r}, "
        f"only in json: {sorted(json_set - txt_set)[:10]!r}"
    )

    # Order matters too (#217): set/length/shape checks above pass on a
    # pure reorder, but the library loads the txt while the demo loads
    # words.json, so drift in word order is still drift.
    first_diff = next(
        (i for i, (txt_word, json_word) in enumerate(
            zip(txt_words, json_words)) if txt_word != json_word),
        None,
    )
    assert txt_words == json_words, (
        f"txt/json word order differs at index {first_diff}: "
        f"txt={txt_words[first_diff]!r} json={json_words[first_diff]!r}"
    )


def test_txt_and_words_json_are_in_sync():
    assert_dictionaries_in_sync(TXT_PATH, JSON_PATH)


def test_sync_detects_added_or_removed_word(tmp_path):
    """Tampering with scratch copies must be detected (files intact)."""
    txt_copy = tmp_path / "google_10000_medium.txt"
    json_copy = tmp_path / "words.json"
    txt_words = TXT_PATH.read_text(encoding="utf-8").splitlines()
    json_copy.write_text(JSON_PATH.read_text(encoding="utf-8"),
                         encoding="utf-8")

    # A word removed from the txt copy desynchronises the sets.
    txt_copy.write_text("\n".join(txt_words[1:]) + "\n", encoding="utf-8")
    with pytest.raises(AssertionError):
        assert_dictionaries_in_sync(txt_copy, json_copy)

    # A word added to the txt copy desynchronises the sets.
    txt_copy.write_text("\n".join(txt_words + ["zzzzextra"]) + "\n",
                        encoding="utf-8")
    with pytest.raises(AssertionError):
        assert_dictionaries_in_sync(txt_copy, json_copy)

    # The bundled files remain untouched and in sync.
    assert_dictionaries_in_sync(TXT_PATH, JSON_PATH)


def test_sync_detects_swapped_adjacent_words(tmp_path):
    """A pure reorder of scratch copies must be detected (#217)."""
    txt_copy = tmp_path / "google_10000_medium.txt"
    json_copy = tmp_path / "words.json"
    txt_words = TXT_PATH.read_text(encoding="utf-8").splitlines()
    json_copy.write_text(JSON_PATH.read_text(encoding="utf-8"),
                         encoding="utf-8")

    # Swap the first two (distinct) words: set, length, and shape are
    # unchanged, so only the ordered-list assertion can catch this.
    assert txt_words[0] != txt_words[1]
    swapped = txt_words[:]
    swapped[0], swapped[1] = swapped[1], swapped[0]
    txt_copy.write_text("\n".join(swapped) + "\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="word order differs"):
        assert_dictionaries_in_sync(txt_copy, json_copy)

    # The bundled files remain untouched and in sync.
    assert_dictionaries_in_sync(TXT_PATH, JSON_PATH)
