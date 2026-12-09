"""Visible keyboard focus on every interactive element (issue #87).

Static checks on assets/css/style.css (no browser in pytest): each
interactive element kind -- nav/CTA links, menu button, hero/contact
buttons, demo tabs, demo inputs, submit buttons, example chips --
must resolve a >=2px :focus-visible outline (or >=2px box-shadow ring)
whose colour reaches 3:1 against the background it sits on (wcag
non-text contrast), so the indicator is visible on light surfaces and
on the dark contact box alike. Mouse users must see no persistent
outline: no plain :focus/base rule may paint an outline, and the demo
input's outline:none must be compensated by its :focus-visible rule.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "assets/css/style.css"

# (label, tag, classes, ancestors[(tag, classes)...], adjacent background)
CASES = [
    ("brand link", "a", {"brand"}, [], "#FAFAF8"),
    ("nav link", "a", set(), [("nav", {"links"})], "#FAFAF8"),
    ("nav CTA", "a", {"nav-cta"}, [], "#FAFAF8"),
    ("menu button", "button", {"menu-btn"}, [], "#FAFAF8"),
    ("mobile nav link", "a", set(), [("nav", {"links"})], "#FAFAF8"),
    ("hero primary CTA", "a", {"btn", "btn-primary"}, [], "#FAFAF8"),
    ("hero ghost CTA", "a", {"btn", "btn-ghost"}, [], "#FAFAF8"),
    ("demo tab", "button", {"demo-tab"}, [], "#FAFAF8"),
    ("demo input", "input", {"demo-input"}, [], "#FFFFFF"),
    ("submit button", "button", {"btn", "btn-primary"}, [], "#FFFFFF"),
    ("example chip", "button", {"example-chip"}, [], "#FFFFFF"),
    ("contact primary CTA", "a", {"btn", "btn-primary"},
     [("div", {"contact-box"})], "#1C1C1A"),
    ("contact ghost CTA", "a", {"btn", "btn-ghost"},
     [("div", {"contact-box"})], "#1C1C1A"),
]


def _rules(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [
        ([s.strip() for s in m.group(1).split(",")], m.group(2))
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)
    ]


def _variables(css):
    root = re.search(r":root\s*\{(.*?)\}", css, re.S)
    assert root, "no :root block in style.css"
    return dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})", root.group(1)))


def _resolve(color, variables):
    color = color.strip()
    match = re.fullmatch(r"var\((--[\w-]+)\)", color)
    if match:
        return variables.get(match.group(1), color)
    if color.lower() in ("white", "#fff", "#ffffff"):
        return "#FFFFFF"
    return color


def _luminance(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(fg, bg):
    hi, lo = max(_luminance(fg), _luminance(bg)), min(_luminance(fg), _luminance(bg))
    return (hi + 0.05) / (lo + 0.05)


def _matches(selector, tag, classes, ancestors):
    """Match a selector (without pseudo-classes) against an element."""
    parts = selector.split()
    compounds = []
    for part in parts:
        part = re.sub(r"::?[a-zA-Z-]+(\([^)]*\))?", "", part)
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
    # Each preceding compound must match some ancestor, in order.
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


def _focus_failures(css):
    variables = _variables(css)
    failures = []
    for label, tag, classes, ancestors, adjacent in CASES:
        width, style, color = 0, "none", None
        shadow_ring = 0
        for selectors, body in _rules(css):
            for selector in selectors:
                if ":focus-visible" not in selector:
                    continue
                if not _matches(selector, tag, classes, ancestors):
                    continue
                for decl in body.split(";"):
                    if ":" not in decl:
                        continue
                    prop, value = (x.strip() for x in decl.split(":", 1))
                    if prop == "outline":
                        m = re.search(r"(\d+(?:\.\d+)?)px", value)
                        width = float(m.group(1)) if m else (0 if "none" in value else 1)
                        if re.search(r"\b(solid|dashed|dotted|double)\b", value):
                            style = "solid"
                        elif "none" in value:
                            style = "none"
                        cm = re.search(r"var\(--[\w-]+\)|#[0-9A-Fa-f]{3,6}|\bwhite\b", value)
                        if cm:
                            color = cm.group(0)
                    elif prop == "outline-width":
                        m = re.search(r"(\d+(?:\.\d+)?)px", value)
                        width = float(m.group(1)) if m else 0
                    elif prop == "outline-style":
                        style = value
                    elif prop == "outline-color":
                        color = value
                    elif prop == "box-shadow" and "none" not in value:
                        nums = [float(n) for n in re.findall(r"(-?\d+(?:\.\d+)?)px", value)]
                        shadow_ring = max([n for n in nums if n > 0] or [0])
        if not ((style != "none" and width >= 2) or shadow_ring >= 2):
            failures.append(
                f"{label}: no >=2px :focus-visible indicator "
                f"(outline {width}px/{style}, ring {shadow_ring}px)")
            continue
        if color:
            resolved = _resolve(color, variables)
            if re.fullmatch(r"#[0-9A-Fa-f]{6}", resolved or ""):
                ratio = _contrast(resolved, adjacent)
                if ratio < 3:
                    failures.append(
                        f"{label}: focus colour {resolved} only {ratio:.2f}:1 "
                        f"against adjacent {adjacent} (< 3:1)")
    return failures


def assert_focus_visible(css):
    failures = _focus_failures(css)
    assert not failures, "\n".join(failures)


def test_every_interactive_element_has_visible_focus():
    assert_focus_visible(CSS_PATH.read_text(encoding="utf-8"))


def test_no_persistent_or_mouse_outline_and_input_compensated():
    css = CSS_PATH.read_text(encoding="utf-8")
    for selectors, body in _rules(css):
        for selector in selectors:
            if ":focus-visible" in selector:
                assert not re.search(r"outline\s*:\s*none", body), (
                    f":focus-visible rule removes outline: {selector}")
                continue
            if ":hover" in selector or ":active" in selector:
                continue
            # Base / plain :focus rules must not paint a persistent outline
            # (mouse users tabbing/clicking see no outline; only keyboard
            # :focus-visible does). The demo input's outline:none is the
            # sole allowed removal, compensated above.
            m = re.search(r"outline\s*:\s*([^;]+)", body)
            if m and m.group(1).strip() != "none":
                raise AssertionError(
                    f"non-:focus-visible rule paints outline: {selector} -> {m.group(1)}")
            if ":focus" in selector and "outline" in body:
                raise AssertionError(f":focus (not -visible) handles outline: {selector}")


def test_focus_visible_check_detects_missing_rules():
    """Stripping all :focus-visible rules must be rejected."""
    css = CSS_PATH.read_text(encoding="utf-8")
    tampered = re.sub(r"[^{}]*:focus-visible[^{}]*\{[^}]*\}", "", css)
    try:
        assert_focus_visible(tampered)
    except AssertionError:
        pass
    else:
        raise AssertionError("check accepted stylesheet with no :focus-visible rules")
    # The real stylesheet remains untouched by the tampered copy.
    assert_focus_visible(css)
