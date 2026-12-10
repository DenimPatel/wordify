"""Skip link is first focusable; exactly one <main> landmark (issue #88).

Static checks on index.html + assets/css/style.css (no browser in
pytest): a 'Skip to demo'/'Skip to main content' link must be the first
focusable element in document order, hidden until focused (off-screen
or clipped in the base rule, restored by :focus/:focus-visible, never
display:none which would remove it from the tab order), and activating
it must land focus on its target (tabindex="-1" inside <main>).
Exactly one <main> wraps hero/demo/how/contact with header/footer
outside it, and heading order h1>h2>h3 is preserved.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}
FOCUSABLE_TAGS = {"button", "input", "select", "textarea"}


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []  # (tag, attrs, ancestors[tuple of (tag, attrs)])
        self.texts = []     # (element_index, text)
        self._stack = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.elements.append((tag, a, tuple(self._stack)))
        if tag not in VOID:
            self._stack.append((tag, a))

    def handle_startendtag(self, tag, attrs):
        self.elements.append((tag, dict(attrs), tuple(self._stack)))

    def handle_endtag(self, tag):
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                del self._stack[i:]
                break

    def handle_data(self, data):
        if data.strip() and self._stack:
            self.texts.append((len(self.elements) - 1, data.strip()))


def _parse(html):
    page = _Page()
    page.feed(html)
    return page


def _is_focusable(tag, attrs):
    if "disabled" in attrs:
        return False
    if tag == "a" and "href" in attrs:
        return True
    if tag in FOCUSABLE_TAGS:
        return True
    tabindex = attrs.get("tabindex")
    return tabindex is not None and tabindex.strip() != "-1"


def _inside(tag_attrs, wanted_tag):
    return any(t == wanted_tag for t, _ in tag_attrs)


def _strip_print_blocks(css):
    """Remove @media print blocks (#192): print-only rules never apply
    on screen; test_app_print.py asserts them separately."""
    out, pos = [], 0
    while True:
        m = re.search(r"@media\s+print\s*\{", css[pos:])
        if not m:
            out.append(css[pos:])
            break
        out.append(css[pos:pos + m.start()])
        depth, i = 1, pos + m.end()
        while i < len(css) and depth:
            if css[i] == "{":
                depth += 1
            elif css[i] == "}":
                depth -= 1
            i += 1
        pos = i
    return "".join(out)


def _rules(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = _strip_print_blocks(css)
    return [
        ([s.strip() for s in m.group(1).split(",")], m.group(2))
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)
    ]


def _skip_link_failures(html, css):
    failures = []
    page = _parse(html)

    # --- exactly one main, primary sections inside, header/footer out ---
    mains = [i for i, (t, a, anc) in enumerate(page.elements) if t == "main"]
    if len(mains) != 1:
        failures.append(f"expected exactly one <main>, found {len(mains)}")
    main_idx = mains[0] if mains else None

    def by_id(wanted):
        for i, (t, a, anc) in enumerate(page.elements):
            if a.get("id") == wanted:
                return i, t, a, anc
        return None

    for section_id in ("top", "demo", "how", "contact"):
        found = by_id(section_id)
        if not found:
            failures.append(f"primary section #{section_id} missing")
        elif not _inside(found[3], "main"):
            failures.append(f"section #{section_id} is not inside <main>")
    for landmark in ("header", "footer"):
        for i, (t, a, anc) in enumerate(page.elements):
            if t == landmark and _inside(anc, "main"):
                failures.append(f"<{landmark}> must be outside <main>")
    if main_idx is not None:
        header_idx = next((i for i, (t, a, anc) in enumerate(page.elements)
                           if t == "header"), None)
        footer_idx = next((i for i, (t, a, anc) in enumerate(page.elements)
                           if t == "footer"), None)
        if header_idx is not None and header_idx > main_idx:
            failures.append("<header> must precede <main>")
        if footer_idx is not None:
            inside = any(_inside(anc, "main") for t, a, anc in page.elements
                         if t == "footer")
            # footer element itself is after main's content sections
            demo = by_id("demo")
            if demo and footer_idx < demo[0]:
                failures.append("<footer> must follow <main> content")
            if inside:
                failures.append("<footer> inside <main>")

    # --- heading order preserved (no level jumps >1 going down) ---
    levels = [int(t[1]) for t, a, anc in page.elements
              if re.fullmatch(r"h[1-6]", t)]
    if not levels or levels[0] != 1:
        failures.append(f"first heading must be h1, got {levels[:1]}")
    for prev, cur in zip(levels, levels[1:]):
        if cur > prev + 1:
            failures.append(f"heading level jumps h{prev} -> h{cur}")
            break

    # --- skip link: first focusable, text, target ---
    focusable = [i for i, (t, a, anc) in enumerate(page.elements)
                 if _is_focusable(t, a)]
    skip_idx = None
    skip_attrs = {}
    for i, (t, a, anc) in enumerate(page.elements):
        if t == "a" and "skip-link" in a.get("class", "").split():
            skip_idx, skip_attrs = i, a
            break
    if skip_idx is None:
        failures.append("no <a class='skip-link'> in index.html")
    else:
        if not focusable or focusable[0] != skip_idx:
            failures.append("skip link is not the first focusable element")
        text = " ".join(txt for idx, txt in page.texts if idx == skip_idx)
        if not re.search(r"skip to (demo|main content)", text, re.I):
            failures.append(f"skip link text must say Skip to demo/main: {text!r}")
        href = skip_attrs.get("href", "")
        if not href.startswith("#") or len(href) < 2:
            failures.append(f"skip link href must be a fragment, got {href!r}")
        else:
            target = by_id(href[1:])
            if not target:
                failures.append(f"skip link target {href} does not exist")
            else:
                t_idx, t_tag, t_attrs, t_anc = target
                if t_attrs.get("tabindex", "").strip() != "-1":
                    failures.append(
                        f"skip target {href} needs tabindex=-1 so focus lands on it")
                if t_tag != "main" and not _inside(t_anc, "main"):
                    failures.append(f"skip target {href} is not inside <main>")

    # --- CSS: hidden until focused, never display:none ---
    base_body = focus_body = ""
    for selectors, body in _rules(css):
        for sel in selectors:
            if sel == ".skip-link":
                base_body += body
            elif sel in (".skip-link:focus", ".skip-link:focus-visible"):
                focus_body += body
    if not base_body:
        failures.append("no .skip-link base rule in style.css")
    else:
        if re.search(r"display\s*:\s*none", base_body):
            failures.append(".skip-link base rule uses display:none (untabbable)")
        positioned = re.search(r"position\s*:\s*(absolute|fixed)", base_body)
        offscreen = re.search(r"(?:^|;)\s*top\s*:\s*-\d", base_body)
        clipped = ("clip" in base_body or "width:1px" in base_body.replace(" ", "")
                   or "height:1px" in base_body.replace(" ", ""))
        if not (positioned and (offscreen or clipped)):
            failures.append(
                ".skip-link base rule must hide it off-screen/clipped "
                "(absolute/fixed + negative top or clipping)")
    if not focus_body:
        failures.append("no .skip-link:focus/:focus-visible rule in style.css")
    else:
        if re.search(r"display\s*:\s*none|visibility\s*:\s*hidden", focus_body):
            failures.append(".skip-link:focus rule must reveal, not hide, the link")
        restored = (re.search(r"(?:^|;)\s*top\s*:\s*(?!-)\d", focus_body)
                    or "clip:auto" in focus_body.replace(" ", "")
                    or "clip-path:none" in focus_body.replace(" ", "")
                    or re.search(r"width\s*:\s*auto", focus_body))
        if not restored:
            failures.append(
                ".skip-link:focus rule must restore it on-screen "
                "(non-negative top, or unclip/reset size)")
    return failures


def assert_skip_link_and_main(html, css):
    failures = _skip_link_failures(html, css)
    assert not failures, "\n".join(failures)


def test_skip_link_first_focusable_and_single_main():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    assert_skip_link_and_main(html, css)


def test_check_detects_missing_skip_link_and_main():
    """Removing the skip link / <main> must be rejected by the check."""
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")
    tampered_html = re.sub(r"<main[^>]*>", "", html)
    tampered_html = re.sub(r"</main>", "", tampered_html)
    tampered_html = re.sub(r'<a[^>]*skip-link[^>]*>.*?</a>', "", tampered_html, flags=re.S)
    tampered_css = re.sub(r"\.skip-link[^{}]*\{[^}]*\}", "", css)
    try:
        assert_skip_link_and_main(tampered_html, tampered_css)
    except AssertionError:
        pass
    else:
        raise AssertionError("check accepted page with no skip link / <main>")
    assert_skip_link_and_main(html, css)
