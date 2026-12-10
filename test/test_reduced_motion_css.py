"""Respect prefers-reduced-motion in CSS (issue #91).

Static checks on assets/css/style.css: under
``@media (prefers-reduced-motion: reduce)`` the html scroll-behaviour
must be ``auto``, ``.reveal`` elements must be visible without the
slide/fade animation, and every CSS transition (reveal, nav, buttons
and the rest) must be disabled or reduced to near-zero. Without the
preference the base rules must be unchanged (smooth scroll, .6s
reveal). The JS reduced-motion paths in app.js (reveal shortcut and
static Trie fallback) must still be present so the CSS does not
double-animate them.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "assets/css/style.css"
JS_PATH = ROOT / "assets/js/app.js"

# (label, tag, classes, ancestors)
CASES = [
    ("reveal", "div", {"reveal"}, []),
    ("nav link", "a", set(), [("nav", {"links"})]),
    ("nav underline", "a", set(), [("nav", {"links"})]),
    ("menu button span", "span", set(), [("button", {"menu-btn"})]),
    ("button", "a", {"btn", "btn-primary"}, []),
    ("demo tab", "button", {"demo-tab"}, []),
    ("demo input", "input", {"demo-input"}, []),
    ("example chip", "button", {"example-chip"}, []),
    ("trie edge", "line", {"trie-edge"}, []),
    ("mobile nav", "nav", {"links"}, []),
]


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


def _split_reduced(css):
    """(css_without_reduced_block, inner_css_of_reduced_block_or_None)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = _strip_print_blocks(css)
    m = re.search(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)\s*\{", css)
    if not m:
        return css, None
    depth, i = 1, m.end()
    while i < len(css) and depth:
        if css[i] == "{":
            depth += 1
        elif css[i] == "}":
            depth -= 1
        i += 1
    inner = css[m.end():i - 1]
    return css[:m.start()] + css[i:], inner


def _rules(chunk):
    rules = []
    if not chunk:
        return rules
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", chunk):
        selectors = [s.strip() for s in m.group(1).split(",") if s.strip()]
        props = {}
        for decl in m.group(2).split(";"):
            if ":" in decl:
                prop, value = (x.strip() for x in decl.split(":", 1))
                props[prop] = value.replace("!important", "").strip()
        if selectors:
            rules.append((selectors, props))
    return rules


def _matches(selector, tag, classes, ancestors):
    parts = selector.split()
    if len(parts) > len(ancestors) + 1:
        return False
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
    # Preceding compounds match the last len(compounds)-1 ancestors, in order.
    for (atag, aclasses), (anc_tag, anc_classes) in zip(
            compounds[:-1], ancestors[len(ancestors) - len(compounds) + 1:]):
        if atag is not None and atag != anc_tag:
            return False
        if not aclasses <= anc_classes:
            return False
    return True


def _effective(base_rules, reduced_rules, tag, classes, ancestors, reduced):
    props = {}
    layers = base_rules + reduced_rules if reduced else base_rules
    for selectors, decls in layers:
        if any(_matches(s, tag, classes, ancestors) for s in selectors):
            props.update(decls)
    return props


def _duration_ms(value):
    """First/only transition duration in ms, or None if not a duration."""
    if value is None:
        return None
    m = re.search(r"(-?\d+(?:\.\d+)?|\.\d+)(ms|s)\b", value.split(",")[0])
    if not m:
        return None
    return float(m.group(1)) * (1 if m.group(2) == "ms" else 1000)


def _transition_ms(props):
    if props.get("transition", "").strip() == "none":
        return 0.0
    if "transition-duration" in props:
        return _duration_ms(props["transition-duration"]) or 0.0
    return _duration_ms(props.get("transition"))


def assert_reduced_motion(css):
    failures = []
    base_css, reduced_css = _split_reduced(css)
    if reduced_css is None:
        raise AssertionError("no @media (prefers-reduced-motion: reduce) block in style.css")
    base_rules, reduced_rules = _rules(base_css), _rules(reduced_css)

    # Criterion 2 (baseline): without the preference, unchanged.
    html_base = _effective(base_rules, [], "html", set(), [], reduced=False)
    if html_base.get("scroll-behavior") != "smooth":
        failures.append(f"base html scroll-behavior {html_base.get('scroll-behavior')!r} != 'smooth'")
    reveal_base = _effective(base_rules, [], "div", {"reveal"}, [], reduced=False)
    if reveal_base.get("opacity") != "0" or _transition_ms(reveal_base) != 600:
        failures.append(f"base .reveal changed: {reveal_base!r}")

    # Criterion 1: under reduced motion.
    html_red = _effective(base_rules, reduced_rules, "html", set(), [], reduced=True)
    if html_red.get("scroll-behavior") != "auto":
        failures.append(f"reduced html scroll-behavior {html_red.get('scroll-behavior')!r} != 'auto'")
    reveal_red = _effective(base_rules, reduced_rules, "div", {"reveal"}, [], reduced=True)
    if reveal_red.get("opacity") != "1":
        failures.append(f"reduced .reveal opacity {reveal_red.get('opacity')!r} != '1'")
    if reveal_red.get("transform") not in ("none", "translateY(0)", "translateY(0px)"):
        failures.append(f"reduced .reveal transform {reveal_red.get('transform')!r} not none/0")
    for label, tag, classes, ancestors in CASES:
        base_ms = _transition_ms(
            _effective(base_rules, [], tag, classes, ancestors, reduced=False))
        red_ms = _transition_ms(
            _effective(base_rules, reduced_rules, tag, classes, ancestors, reduced=True))
        if base_ms and (red_ms is None or red_ms > 1):
            failures.append(
                f"{label}: transition {red_ms}ms under reduced motion (base {base_ms}ms), want ~0")
    assert not failures, "\n".join(failures)


def test_css_respects_prefers_reduced_motion():
    assert_reduced_motion(CSS_PATH.read_text(encoding="utf-8"))


def test_reduced_motion_check_detects_missing_block():
    """Stripping the reduced-motion block must be rejected."""
    css = CSS_PATH.read_text(encoding="utf-8")
    tampered, _ = _split_reduced(css)
    try:
        assert_reduced_motion(tampered)
    except AssertionError:
        pass
    else:
        raise AssertionError("check accepted stylesheet with no reduced-motion block")
    assert_reduced_motion(css)


def test_js_reduced_motion_fallbacks_intact():
    """Criterion 3: JS reveal shortcut + static Trie fallback stay."""
    js = JS_PATH.read_text(encoding="utf-8")
    assert js.count("matchMedia('(prefers-reduced-motion: reduce)')") >= 2
    assert "prefersReduced" in js and "el.classList.add('is-visible')" in js
    m = re.search(r"if \(prefersReducedMotion\) \{(.*?)\} else if", js, re.S)
    assert m, "static Trie reduced-motion branch not found"
    branch = m.group(1)
    assert "'found'" in branch and "loop(" not in branch and "runSearch" not in branch
