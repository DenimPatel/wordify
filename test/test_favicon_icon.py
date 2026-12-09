"""Home page must declare an inline SVG favicon (issue #102).

Without <link rel="icon"> browsers request /favicon.ico, which 404s
(the sole console error in baseline #60). The home page must declare
an icon in <head> -- an inline SVG data URI (no network request, works
under the /wordify/ subpath) or a relative assets/favicon.svg -- and
match the branded data-URI icon already used by 404.html (#83).
"""

import re
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []  # (tag, attrs)
        self._stack = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))
        if tag not in VOID:
            self._stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def handle_endtag(self, tag):
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i] == tag:
                del self._stack[i:]
                break


def _icon_hrefs(html):
    page = _Page()
    page.feed(html)
    return [a.get("href", "").strip() for t, a in page.elements
            if t == "link" and "icon" in a.get("rel", "").split()]


def _failures(html, notfound_html=None):
    failures = []
    head_end = html.lower().index("</head>") if "</head>" in html.lower() else -1
    hrefs = _icon_hrefs(html)
    if not hrefs:
        return ["index.html must declare a <link rel=\"icon\"> in <head>"]
    # Icon declaration must live in <head>, before </head>.
    m = re.search(r'<link[^>]*rel="[^"]*\bicon\b[^"]*"[^>]*>', html, re.I)
    if not m or (head_end != -1 and m.start() > head_end):
        failures.append("icon link must be inside <head>")
    href = hrefs[0]
    if href.startswith("data:image/svg+xml"):
        decoded = urllib.parse.unquote(href.split(",", 1)[-1])
        if "<svg" not in decoded or "viewBox" not in decoded:
            failures.append(f"data-URI icon must be an SVG, got {decoded[:80]!r}")
    elif href in ("assets/favicon.svg", "./assets/favicon.svg"):
        if not (ROOT / "assets/favicon.svg").is_file():
            failures.append("file icon assets/favicon.svg must exist")
    else:
        failures.append(
            f"icon href must be an inline SVG data URI or "
            f"assets/favicon.svg, got {href!r}")
    if notfound_html is not None:
        other = _icon_hrefs(notfound_html)
        if other != hrefs[:1]:
            failures.append(
                f"home icon must match 404.html icon, got {hrefs[:1]} vs {other}")
    return failures


def _read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_home_declares_inline_svg_favicon_matching_404():
    assert not _failures(_read("index.html"), _read("404.html"))


def test_favicon_check_rejects_missing_and_network_icons():
    html, notfound = _read("index.html"), _read("404.html")
    stripped = re.sub(r'<link[^>]*rel="[^"]*\bicon\b[^"]*"[^>]*>', "", html, flags=re.I)
    assert _failures(stripped, notfound), "check accepted page with no icon link"
    network = re.sub(r'href="data:image/svg\+xml[^"]*"', 'href="/favicon.ico"', html, count=1)
    assert _failures(network, notfound), "check accepted a /favicon.ico network icon"
    assert not _failures(html, notfound)
