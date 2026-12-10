"""Clear buttons + mobile keyboard attributes (#168)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _tag(html, element_id):
    m = re.search(rf'<(?:input|button)[^>]*id="{element_id}"[^>]*>', html)
    assert m, element_id
    return m.group(0)


def test_number_input_keyboard_attrs():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    tag = _tag(html, "numberInput")
    assert 'autocomplete="tel"' in tag
    assert 'inputmode="numeric"' in tag


def test_words_input_keyboard_attrs():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    tag = _tag(html, "wordsInput")
    assert 'autocapitalize="characters"' in tag
    assert 'autocorrect="off"' in tag
    assert 'spellcheck="false"' in tag


def test_clear_buttons_present_and_non_submit():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    for cid, label in (("numberClear", "Clear phone number"),
                       ("wordsClear", "Clear word or number")):
        tag = _tag(html, cid)
        assert 'type="button"' in tag, tag
        assert f'aria-label="{label}"' in tag, tag


def test_clear_wiring_clears_and_refocuses():
    js = (ROOT / "assets/js/app.js").read_text(encoding="utf-8")
    assert "wireClear('numberClear'" in js
    assert "wireClear('wordsClear'" in js
    # Handler wipes value/error/result and refocuses the input.
    assert "inputEl.value = '';" in js
    assert "resultEl.innerHTML = '';" in js
    assert "inputEl.focus();" in js
