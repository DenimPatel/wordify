"""Vanity readiness checklist + availability disclaimer (#198)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_checklist_in_both_panels():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert html.count("Before you use a number like this") == 2
    assert html.count("does not reserve, register or check availability") == 2
    for needle in ("Check availability with your carrier",
                   "trademark", "domain/social handles",
                   "not legal advice"):
        assert html.count(needle) >= 2, needle


def test_no_fake_availability_claim():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    # Honest disclaimer only: never present a result as available.
    assert "is available" not in html
    assert "reserved for you" not in html


def test_readme_assumptions_consistent():
    readme = (ROOT / "README.MD").read_text(encoding="utf-8")
    assert "does not reserve, register, or check availability" in readme
    assert "not legal advice" in readme
