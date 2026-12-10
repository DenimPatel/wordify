"""Reveal content must be visible without JavaScript (issue #92).

Static checks on index.html: a ``<noscript>`` style in ``<head>``,
after the stylesheet link (so it wins the cascade at equal
specificity), must set ``.reveal`` to opacity 1 / no transform.
With JS enabled browsers ignore noscript styles, so the base
``.reveal{opacity:0}`` + IntersectionObserver ``.is-visible``
animation and the #91 reduced-motion block stay untouched.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "index.html"
CSS_PATH = ROOT / "assets/css/style.css"


def _noscript_reveal_props(html):
    """Props of the .reveal rule inside the first <noscript><style>."""
    m = re.search(r"<noscript>\s*<style>(.*?)</style>\s*</noscript>", html, re.S | re.I)
    if not m:
        return None
    rule = re.search(r"\.reveal\s*\{([^{}]*)\}", m.group(1))
    if not rule:
        return None
    props = {}
    for decl in rule.group(1).split(";"):
        if ":" in decl:
            k, v = (x.strip() for x in decl.split(":", 1))
            props[k] = v.replace("!important", "").strip()
    return props


def assert_nojs_reveal_visible(html):
    assert _noscript_reveal_props(html) is not None, "no <noscript> .reveal style in index.html"
    props = _noscript_reveal_props(html)
    assert props.get("opacity") == "1", f"noscript .reveal opacity {props.get('opacity')!r} != '1'"
    assert props.get("transform") in ("none", "translateY(0)", "translateY(0px)"), (
        f"noscript .reveal transform {props.get('transform')!r} not none/0")
    # Must come after the stylesheet link so it wins at equal specificity.
    link = html.index('href="assets/css/style.css"')
    noscript = re.search(r"<noscript>", html, re.I).start()
    assert noscript > link, "noscript style must follow the stylesheet link"
    assert noscript < html.index("</head>"), "noscript style must be in <head>"


def test_reveal_visible_without_javascript():
    assert_nojs_reveal_visible(HTML_PATH.read_text(encoding="utf-8"))


def test_nojs_check_detects_missing_noscript():
    html = HTML_PATH.read_text(encoding="utf-8")
    tampered = re.sub(r"<noscript>.*?</noscript>", "", html, count=1, flags=re.S | re.I)
    try:
        assert_nojs_reveal_visible(tampered)
    except AssertionError:
        pass
    else:
        raise AssertionError("check accepted page with no noscript reveal style")
    assert_nojs_reveal_visible(html)


def test_base_reveal_animation_unchanged_for_js_users():
    """#91/#92: base rule stays hidden-until-visible with .6s transition."""
    css = CSS_PATH.read_text(encoding="utf-8")
    base = re.search(r"(?<![\w.-])\.reveal\s*\{([^{}]*)\}", css)
    assert base, "base .reveal rule missing"
    assert "opacity:0" in base.group(1) and "translateY(16px)" in base.group(1)
    assert ".reveal.is-visible" in css and "opacity:1" in css
    # All 17 reveal elements present: original 10 plus FAQ section
    # head + 6 items (#193), all under the same no-JS static fallback.
    html = HTML_PATH.read_text(encoding="utf-8")
    assert len(re.findall(r'class="[^"]*\breveal\b', html)) == 17
