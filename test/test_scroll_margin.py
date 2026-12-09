"""Anchors clear the sticky header via scroll-margin-top (issue #81).

Static checks on index.html + assets/css/style.css (no browser in
pytest): every ``section[id]`` -- #top, #demo (the skip-link target),
#how, #contact -- must carry a ``scroll-margin-top`` at least the
sticky header height, at every width, so a fragment jump lands the
section below the header instead of depending on section padding
accidentally clearing it. Measured rendered header height
2026-12-09 (Chromium): 84.19px at 1280px, 85px at 390px; the static
floor derived from the CSS (nav padding + tallest nav child +
border) is 81px. scroll-margin does not affect layout at rest, so
section/hero padding and smooth scrolling must be unchanged.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "assets/css/style.css"
HTML_PATH = ROOT / "index.html"

# Measured rendered header height (max over 1280px and 390px), see docstring.
MEASURED_HEADER_PX = 85.0


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = []  # (id, classes)
        self.frag_hrefs = []  # hrefs like "#demo"
        self.skip_href = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section" and a.get("id"):
            self.sections.append((a["id"], set(a.get("class", "").split())))
        if tag == "a":
            href = a.get("href", "")
            if href.startswith("#") and len(href) > 1:
                self.frag_hrefs.append(href[1:])
            if "skip-link" in a.get("class", "").split():
                self.skip_href = href


def _rules(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [
        ([s.strip() for s in m.group(1).split(",") if s.strip()], m.group(2))
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)
    ]


def _root_px_vars(css):
    root = re.search(r":root\s*\{(.*?)\}", css, re.S)
    if not root:
        return {}
    return {
        name: float(val)
        for name, val in re.findall(r"(--[\w-]+)\s*:\s*(\d+(?:\.\d+)?)px", root.group(1))
    }


def _px(value, variables):
    value = value.strip().replace("!important", "").strip()
    m = re.fullmatch(r"var\((--[\w-]+)\)", value)
    if m:
        return variables.get(m.group(1))
    m = re.fullmatch(r"(\d+(?:\.\d+)?)px", value)
    return float(m.group(1)) if m else None


def _matches_section(selector, section_id, classes):
    """True if a simple selector can match <section id=.. class=..>."""
    sel = re.sub(r"::?[a-zA-Z-]+(\([^)]*\))?", "", selector).strip()
    if not sel or " " in sel or sel == "*":
        return sel == "*"
    # Attribute selectors ([id] etc.): every candidate has an id.
    sel = re.sub(r"\[[^\]]*\]", "", sel)
    ids = re.findall(r"#([\w-]+)", sel)
    if ids and section_id not in ids:
        return False
    sel_classes = set(re.findall(r"\.([\w-]+)", sel))
    if not sel_classes <= classes:
        return False
    tag = re.sub(r"[#.][\w-]+", "", sel)
    return tag in ("", "section")


def _scroll_margins(css, section_id, classes):
    """Every scroll-margin-top declared for this section, in order."""
    variables = _root_px_vars(css)
    values = []
    for selectors, body in _rules(css):
        decl = re.search(r"scroll-margin-top\s*:\s*([^;]+)", body)
        if not decl:
            continue
        if any(_matches_section(s, section_id, classes) for s in selectors):
            values.append(_px(decl.group(1), variables))
    return values


def _header_static_height(css):
    """Nav padding (top+bottom) + tallest min-height child + border."""
    variables = _root_px_vars(css)
    padding = 0.0
    min_heights = []
    border = 0.0
    for selectors, body in _rules(css):
        props = {
            k.strip(): v.strip()
            for decl in body.split(";")
            if ":" in decl
            for k, v in [decl.split(":", 1)]
        }
        if ".nav-inner" in selectors and "padding" in props:
            parts = [_px(p, variables) for p in props["padding"].split()]
            if parts and parts[0] is not None:
                padding = parts[0] + (parts[2] if len(parts) > 2 else parts[0])
        if "min-height" in props:
            val = _px(props["min-height"], variables)
            if val is not None and any(
                s in selectors
                for s in (".brand", ".nav-cta", ".menu-btn", "nav.links a")
            ):
                min_heights.append(val)
        if "header.nav" in selectors and "border-bottom" in props:
            m = re.search(r"(\d+(?:\.\d+)?)px", props["border-bottom"])
            border = float(m.group(1)) if m else 0.0
    return padding + (max(min_heights) if min_heights else 0.0) + border


def assert_scroll_margin_clears_header(html, css):
    failures = []
    page = _Page()
    page.feed(html)
    required = max(_header_static_height(css), MEASURED_HEADER_PX)

    section_ids = [sid for sid, _ in page.sections]
    for must in ("top", "demo", "how", "contact"):
        if must not in section_ids:
            failures.append(f"section #{must} missing from index.html")
    # Every fragment target linked from the page (incl. skip link) is a section.
    for target in sorted(set(page.frag_hrefs)):
        if target not in section_ids:
            failures.append(f"fragment target #{target} is not a section[id]")
    if not page.skip_href or page.skip_href.lstrip("#") not in section_ids:
        failures.append(f"skip-link target {page.skip_href!r} is not a section[id]")

    for section_id, classes in page.sections:
        values = _scroll_margins(css, section_id, classes)
        if not values:
            failures.append(
                f"#{section_id}: no scroll-margin-top "
                f"(needs >= {required:.0f}px to clear the sticky header)")
            continue
        if any(v is None for v in values):
            failures.append(f"#{section_id}: unparseable scroll-margin-top {values}")
        elif min(values) < required:
            failures.append(
                f"#{section_id}: scroll-margin-top {min(values):.0f}px "
                f"< header height {required:.0f}px at some width")

    # Criterion 2: no layout change at rest -- padding/smooth-scroll intact.
    flat = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", css, flags=re.S))
    if not re.search(r"section\{padding:96px 0;", flat):
        failures.append("section padding changed (base must stay 96px 0)")
    if not re.search(r"\.hero\{padding:110px 0 90px;", flat):
        failures.append("hero padding changed (must stay 110px 0 90px)")
    if not re.search(r"html\{scroll-behavior:smooth;\}", flat) and \
            "scroll-behavior:smooth" not in flat:
        failures.append("html scroll-behavior must stay smooth")
    assert not failures, "\n".join(failures)


def test_anchored_sections_clear_sticky_header():
    assert_scroll_margin_clears_header(
        HTML_PATH.read_text(encoding="utf-8"),
        CSS_PATH.read_text(encoding="utf-8"))


def test_scroll_margin_check_detects_missing_margin():
    """Zeroing scroll-margin-top must be rejected (heading under header)."""
    html = HTML_PATH.read_text(encoding="utf-8")
    css = CSS_PATH.read_text(encoding="utf-8")
    tampered = re.sub(r"scroll-margin-top\s*:\s*[^;]+", "scroll-margin-top:0px", css)
    if tampered == css:
        tampered = css + "\nsection[id]{scroll-margin-top:0px;}\n"
    try:
        assert_scroll_margin_clears_header(html, tampered)
    except AssertionError:
        pass
    else:
        raise AssertionError("check accepted sections with no scroll clearance")
    assert_scroll_margin_clears_header(html, css)
