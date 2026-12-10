"""Trie animation text alternative + live search status (issue #93).

The decorative SVG stays aria-hidden; sighted animation states get an
AT-available text equivalent: a static (visually-hidden) description
referenced via aria-describedby containing the exact outcome for all
five searches, and #trieResult as a polite live region (same #85
role=status/aria-live=polite pattern, not a duplicate region).
Static HTML presence also covers the reduced-motion/no-JS path.
"""

from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

OUTCOMES = ["CAR found", "CARD found", "CARS not found", "CAT found", "DOG found"]


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.by_id = {}
        self.attrs_seen = []
        self.text_by_id = {}
        self._stack = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.attrs_seen.append(a)
        self._stack.append((tag, a.get("id")))
        if "id" in a:
            self.by_id[a["id"]] = a

    def handle_endtag(self, tag):
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                del self._stack[i:]
                break

    def handle_data(self, data):
        for _tag, el_id in self._stack:
            if el_id:
                self.text_by_id[el_id] = self.text_by_id.get(el_id, "") + data


def _page():
    page = _Page()
    page.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    return page


def test_trie_result_is_polite_live_region():
    attrs = _page().by_id.get("trieResult", {})
    assert attrs.get("role") == "status", f"role={attrs.get('role')!r}"
    assert attrs.get("aria-live") == "polite", f"aria-live={attrs.get('aria-live')!r}"


def test_text_alternative_has_all_five_outcomes():
    page = _page()
    text = " ".join(page.text_by_id.get("trieDescription", "").split())
    assert text, "#trieDescription missing/empty in static HTML"
    for outcome in OUTCOMES:
        assert outcome in text, f"{outcome!r} not in description: {text!r}"


def test_description_referenced_and_not_duplicate_live_region():
    page = _page()
    described = [
        a for a in page.attrs_seen
        if "trieDescription" in a.get("aria-describedby", "").split()
    ]
    assert described, "no element aria-describedby=trieDescription"
    desc = page.by_id.get("trieDescription", {})
    assert "visually-hidden" in desc.get("class", ""), f"class={desc.get('class')!r}"
    # Not a second live region: announcements come only from #trieResult (#85).
    assert desc.get("aria-live") is None
    assert desc.get("role") != "status"


def test_svg_stays_decorative_and_css_hides_description():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert 'class="trie-svg"' in html and 'aria-hidden="true"' in html
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    assert ".visually-hidden" in css


def test_animation_does_not_steal_focus():
    app_js = (ROOT / "assets/js/app.js").read_text(encoding="utf-8")
    trie_block = app_js[app_js.index("// trie search animation"):]
    # Auto-animation (loop/IntersectionObserver) must never move focus.
    # The one permitted focus call is the user-initiated Step button
    # (#173), which refocuses the status line on explicit click.
    assert trie_block.count(".focus(") == 1
    step_start = trie_block.index("stepBtn.addEventListener")
    step_end = trie_block.index("});", step_start)
    assert ".focus(" in trie_block[step_start:step_end]
