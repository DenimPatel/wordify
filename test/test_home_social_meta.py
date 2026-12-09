"""Home head must declare OG/Twitter meta and theme-color (issue #121).

Shared demo links should unfurl with title/description and mobile
browser chrome should get the site background colour. No
og:image/twitter:image: no suitable image exists in-repo (that asset
is excluded from #121, see related tracker #30).
"""

import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}
LIVE_URL = "https://denimpatel.github.io/wordify/"


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []  # (tag, attrs)
        self.texts = []  # (element_index, text)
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

    def handle_data(self, data):
        if data.strip() and self._stack:
            self.texts.append((len(self.elements) - 1, data.strip()))


def _head_metas(html):
    """(property/name -> content) for meta tags inside <head> only."""
    head_end = html.lower().index("</head>") if "</head>" in html.lower() else len(html)
    head = html[:head_end]
    page = _Page()
    page.feed(head)
    props, names, title = {}, {}, ""
    for tag, attrs in page.elements:
        if tag == "meta":
            key = attrs.get("property") or attrs.get("name")
            if key:
                (props if "property" in attrs else names)[key] = attrs.get("content", "").strip()
    title = " ".join(t for i, t in page.texts if page.elements[i][0] == "title").strip()
    return props, names, title


def _bg_token():
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    m = re.search(r"--bg\s*:\s*([^;]+);", css)
    return m.group(1).strip() if m else None


def _failures(html):
    failures = []
    props, names, title = _head_metas(html)
    if props.get("og:title") != title or not title:
        failures.append(f"og:title must mirror <title> {title!r}, got {props.get('og:title')!r}")
    if props.get("og:description") != names.get("description") or not names.get("description"):
        failures.append("og:description must mirror meta description")
    if props.get("og:type") != "website":
        failures.append(f"og:type must be 'website', got {props.get('og:type')!r}")
    if props.get("og:url") != LIVE_URL:
        failures.append(f"og:url must be {LIVE_URL}, got {props.get('og:url')!r}")
    if names.get("twitter:card") != "summary":
        failures.append(f"twitter:card must be 'summary', got {names.get('twitter:card')!r}")
    if names.get("twitter:title") != props.get("og:title"):
        failures.append("twitter:title must mirror og:title")
    if names.get("twitter:description") != props.get("og:description"):
        failures.append("twitter:description must mirror og:description")
    for bad in ("og:image", "twitter:image"):
        if bad in props or bad in names:
            failures.append(f"{bad} must be absent (no image asset in-repo, #121 excludes it)")
    bg = _bg_token()
    if not bg:
        failures.append("CSS --bg token not found")
    elif names.get("theme-color", "").lower() != bg.lower():
        failures.append(f"theme-color must match --bg {bg!r}, got {names.get('theme-color')!r}")
    return failures


def _read():
    return (ROOT / "index.html").read_text(encoding="utf-8")


def test_home_head_declares_social_meta_and_theme_color():
    assert not _failures(_read())


def test_social_meta_check_rejects_missing_metas_and_wrong_theme_color():
    html = _read()
    stripped = re.sub(r'<meta[^>]*(?:og:|twitter:|theme-color)[^>]*>', "", html, flags=re.I)
    assert _failures(stripped), "check accepted page with social/theme metas removed"
    wrong_url = html.replace(LIVE_URL, "https://example.com/")
    assert _failures(wrong_url), "check accepted a non-live og:url"
    with_image = html.replace(
        '<meta property="og:type"',
        '<meta property="og:image" content="https://denimpatel.github.io/wordify/og.png">\n<meta property="og:type"')
    # Only a failure if the anchor existed (i.e. metas present in this checkout).
    if 'property="og:type"' in html:
        assert _failures(with_image), "check accepted an og:image pointing at a non-existent asset"
    assert not _failures(html)
