"""Live regions announce demo results/errors to screen readers (issue #85).

Static checks parse index.html for role=status/aria-live on the result
containers and role=alert on the error elements. The chip guard checks
app.js: chip auto-submit must go through the form submit (so results
land in the live regions) without any focus() call that would move
keyboard focus away from the chip.
"""

from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.by_id = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.by_id[a["id"]] = a


def _page():
    page = _Page()
    page.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    return page


def test_results_are_polite_live_regions():
    page = _page()
    for result_id in ("numberResult", "wordsResult"):
        attrs = page.by_id.get(result_id, {})
        assert attrs.get("role") == "status", f"#{result_id} role={attrs.get('role')!r}"
        assert attrs.get("aria-live") == "polite", \
            f"#{result_id} aria-live={attrs.get('aria-live')!r}"


def test_errors_are_alerts():
    page = _page()
    for error_id in ("numberError", "wordsError"):
        attrs = page.by_id.get(error_id, {})
        assert attrs.get("role") == "alert", f"#{error_id} role={attrs.get('role')!r}"


def test_chip_autosubmit_does_not_move_focus():
    app_js = (ROOT / "assets/js/app.js").read_text(encoding="utf-8")
    start = app_js.index("// example chips")
    end = app_js.index("// trie search animation")
    chip_block = app_js[start:end]
    assert "requestSubmit" in chip_block
    assert ".focus(" not in chip_block
