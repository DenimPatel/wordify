"""Curated surprise pools verified against the bundled dictionary (#174)."""
import re
from pathlib import Path

from algorithm.wordifier import Wordifier

ROOT = Path(__file__).resolve().parent.parent


def _pool(name):
    src = (ROOT / "assets/js/app.js").read_text(encoding="utf-8")
    m = re.search(rf"{name} = \[(.*?)\];", src, re.S)
    assert m, name
    return re.findall(r"'([^']+)'", m.group(1))


def test_number_pool_every_entry_matches():
    pool = _pool("SURPRISE_NUMBERS")
    assert len(pool) >= 4
    wordifier = Wordifier.with_bundled_dictionary()
    for value in pool:
        assert wordifier.all_wordifications(value), value


def test_words_pool_every_entry_converts():
    pool = _pool("SURPRISE_WORDS")
    assert len(pool) >= 4
    for value in pool:
        digits = Wordifier.words_to_number(value)
        assert digits.isdigit(), (value, digits)


def test_hero_and_surprise_controls_in_html():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert 'id="heroExample"' in html and 'href="#demo"' in html
    assert 'id="numberSurprise"' in html
    assert 'id="wordsSurprise"' in html
    assert html.count("Surprise me") == 2
