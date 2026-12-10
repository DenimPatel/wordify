"""Demo FAQ section (#193): mechanics answers must match enforced rules."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _faq_html():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<section id="faq">(.*?)</section>', html, re.S)
    assert m, "faq section missing"
    return m.group(1)


def test_faq_answers_core_questions():
    faq = _faq_html()
    for needle in ("first two digits", "9878SCHOOL", "0 or 1",
                   "13", "No wordification found", "(987) 872-4665",
                   "Words → Number", "ASCII"):
        assert needle in faq, needle
    assert faq.count("faq-item") >= 5


def test_faq_link_and_anchor_structure():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert 'href="#faq"' in html
    assert '<section id="faq">' in html
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    # Global section[id] scroll-margin covers the sticky header (#faq too).
    assert "section[id]{scroll-margin-top:96px;}" in css
    assert ".faq-item" in css


def test_faq_visible_without_js():
    faq = _faq_html()
    # No reveal-only hiding without JS: items carry .reveal but the
    # <noscript> static fallback covers them (same as other sections).
    assert "reveal" in faq
    assert ".reveal{opacity:1;transform:none;}" in (ROOT / "index.html").read_text(encoding="utf-8")
