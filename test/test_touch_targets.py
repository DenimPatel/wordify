"""Interactive targets are at least 44x44 CSS px (issue #90).

Static checks on assets/css/style.css (no browser in pytest): every
visible interactive element -- skip link, brand, desktop nav links,
nav CTA, menu button, primary/ghost buttons (hero, submit, contact),
demo tabs, demo inputs and example chips -- must carry an effective
min-height and min-width of at least 44px at both desktop (1280px)
and mobile (390px) widths. Padding alone is not accepted: a taller
font fallback could shrink the box back under 44px, whereas
min-height/min-width guarantee the bounding box. Full-width mobile
nav rows (width:100%) are checked by height only, and the nav CTA
(display:none at <=640px) is checked only where it is visible.
Pill radii must be preserved. Browser bounding boxes are verified
separately (Playwright at 1280/390/320px).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "assets/css/style.css"

# (label, tag, classes, ancestors, check_width)
CASES = [
    ("skip link", "a", {"skip-link"}, [], True),
    ("brand link", "a", {"brand"}, [], True),
    ("nav link", "a", set(), [("nav", {"links"})], True),
    ("nav CTA", "a", {"nav-cta"}, [], True),
    ("menu button", "button", {"menu-btn"}, [], True),
    ("hero primary CTA", "a", {"btn", "btn-primary"}, [], True),
    ("hero ghost CTA", "a", {"btn", "btn-ghost"}, [], True),
    ("demo tab", "button", {"demo-tab"}, [], True),
    ("demo input", "input", {"demo-input"}, [], True),
    ("submit button", "button", {"btn", "btn-primary"}, [], True),
    ("example chip", "button", {"example-chip"}, [], True),
    ("contact primary CTA", "a", {"btn", "btn-primary"},
     [("div", {"contact-box"})], True),
    ("contact ghost CTA", "a", {"btn", "btn-ghost"},
     [("div", {"contact-box"})], True),
]

WIDTHS = (1280, 390)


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


def _parse_rules(css):
    """Return [(media_max_width_or_None, [selectors], {prop: value})] in order."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = _strip_print_blocks(css)
    rules = []

    def add(chunk, media):
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", chunk):
            selectors = [s.strip() for s in m.group(1).split(",") if s.strip()]
            # Sub-chunks of a media block may still start with the tail of
            # an "@media ..." prelude if braces were unbalanced; skip those.
            if any(s.startswith("@") for s in selectors):
                continue
            props = {}
            for decl in m.group(2).split(";"):
                if ":" in decl:
                    prop, value = (x.strip() for x in decl.split(":", 1))
                    props[prop] = value
            if selectors:
                rules.append((media, selectors, props))

    pos = 0
    while True:
        m = re.search(r"@media\s*([^{]+)\{", css[pos:])
        if not m:
            add(css[pos:], None)
            break
        start = pos + m.start()
        add(css[pos:start], None)
        cond = re.search(r"max-width\s*:\s*(\d+)px", m.group(1))
        media = int(cond.group(1)) if cond else None
        depth, i = 1, pos + m.end()
        while i < len(css) and depth:
            if css[i] == "{":
                depth += 1
            elif css[i] == "}":
                depth -= 1
            i += 1
        add(css[pos + m.end():i - 1], media)
        pos = i
    return rules


def _matches(selector, tag, classes, ancestors):
    parts = selector.split()
    compounds = []
    for part in parts:
        part = re.sub(r"::?[a-zA-Z-]+(\([^)]*\))?", "", part)
        part = re.sub(r"#[\w-]+", "", part)
        if part in ("", "*"):
            compounds.append((None, set()))
        else:
            bits = part.split(".")
            compounds.append((bits[0] or None, set(bits[1:])))
    etag, eclasses = compounds[-1]
    if etag and etag != tag:
        return False
    if not eclasses <= classes:
        return False
    idx = 0
    for atag, aclasses in compounds[:-1]:
        found = False
        while idx < len(ancestors):
            tag_ok = atag is None or atag == ancestors[idx][0]
            if tag_ok and aclasses <= ancestors[idx][1]:
                found = True
                idx += 1
                break
            idx += 1
        if not found:
            return False
    return True


def _effective(rules, tag, classes, ancestors, width):
    props = {}
    for media, selectors, decls in rules:
        if media is not None and width > media:
            continue
        for selector in selectors:
            if _matches(selector, tag, classes, ancestors):
                props.update(decls)
    return props


def _px(value):
    m = re.search(r"(-?\d+(?:\.\d+)?)px", value or "")
    return float(m.group(1)) if m else None


def _target_failures(css):
    rules = _parse_rules(css)
    failures = []
    for label, tag, classes, ancestors, _check in CASES:
        for width in WIDTHS:
            props = _effective(rules, tag, classes, ancestors, width)
            if props.get("display") == "none":
                continue
            min_h = _px(props.get("min-height"))
            if min_h is None or min_h < 44:
                failures.append(
                    f"{label} @{width}px: min-height {props.get('min-height')!r} < 44px")
            # Full-width rows and the flex demo input (min-width:220px)
            # satisfy width by layout; everything else needs min-width.
            if props.get("width") == "100%":
                continue
            min_w = _px(props.get("min-width"))
            if min_w is None or min_w < 44:
                failures.append(
                    f"{label} @{width}px: min-width {props.get('min-width')!r} < 44px "
                    f"(and not width:100%)")
    # Pill shapes preserved.
    for sel in (".nav-cta", ".demo-tab", ".example-chip"):
        radii = [p.get("border-radius") for _m, sels, p in rules if sel in sels]
        if not radii or "999px" not in radii:
            failures.append(f"{sel}: pill border-radius 999px not preserved: {radii}")
    return failures


def assert_touch_targets(css):
    failures = _target_failures(css)
    assert not failures, "\n".join(failures)


def test_all_interactive_targets_at_least_44px():
    assert_touch_targets(CSS_PATH.read_text(encoding="utf-8"))


def test_touch_target_check_detects_shrinking():
    """Removing the min-size guarantees must be rejected."""
    css = CSS_PATH.read_text(encoding="utf-8")
    tampered = re.sub(r"min-(height|width)\s*:[^;]+;", "", css)
    try:
        assert_touch_targets(tampered)
    except AssertionError:
        pass
    else:
        raise AssertionError("check accepted stylesheet without 44px guarantees")
    assert_touch_targets(css)
