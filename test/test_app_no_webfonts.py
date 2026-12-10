"""No webfonts (#167): the demo's 'no data leaves your device' claim must
be literally true — no Google Fonts requests, system font stacks only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_no_google_fonts_requests():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html


def test_no_webfont_families_in_css():
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    assert "Manrope" not in css
    assert "Inter" not in css
    assert "system-ui" in css
