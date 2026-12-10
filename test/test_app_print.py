"""Print-friendly demo results (#192): stylesheet + buttons + wiring."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _print_block():
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    m = re.search(r"@media print\s*\{(.*)\}\s*$", css, re.S)
    assert m, "@media print block missing at stylesheet end"
    return m.group(1)


def test_print_buttons_and_wiring():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert 'id="numberPrint"' in html
    assert 'id="wordsPrint"' in html
    js = (ROOT / "assets/js/app.js").read_text(encoding="utf-8")
    assert "wirePrint('numberPrint')" in js
    assert "wirePrint('wordsPrint')" in js
    assert "window.print()" in js


def test_print_stylesheet_hides_chrome_keeps_results():
    block = _print_block()
    for needle in ("header", "footer", ".hero", "#how", "#faq", "#contact",
                   ".demo-tabs", ".copy-btn", ".export-row", ".recent-block",
                   ".demo-panel.active", ".reveal", "opacity:1"):
        assert needle in block, needle


def test_screen_css_unchanged_outside_print_block():
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    screen = css.split("@media print")[0]
    # Base demo panel rules still present for screen.
    assert ".demo-panel{display:none;}" in screen
    assert ".demo-panel.active{display:block;}" in screen
