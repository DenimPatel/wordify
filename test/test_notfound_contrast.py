"""WCAG AA contrast for the Trie 'not found' text colours (issue #122).

The 13.5px bold .trie-result.notfound label (and the same-coloured
.trie-node.notfound text) must reach 4.5:1. The original #B3432B on
#F4E2DC was 4.46:1. .demo-error uses #B3432B on --surface (white),
where it passes, and is kept as a guard. Only the notfound text
colour may change; its background must not be lightened to cheat.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "assets/css/style.css"
EXPECTED_NOTFOUND_BG = "#F4E2DC"
OLD_NOTFOUND_FG = "#B3432B"


def _rule(css, selector):
    # Anchor at line start so ancestor-scoped overrides (e.g. the
    # html[data-contrast="high"] rules from #202) are not mistaken
    # for the base rule this AA pin guards.
    match = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert match, f"no rule for {selector} in style.css"
    return match.group(1)


def _property(rule_body, name):
    match = re.search(rf"(?<![\w-]){name}\s*:\s*(#[0-9A-Fa-f]{{6}})", rule_body)
    assert match, f"no {name} in rule {rule_body!r}"
    return match.group(1).upper()


def _luminance(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        channel / 12.92 if channel <= 0.03928
        else ((channel + 0.055) / 1.055) ** 2.4
        for channel in rgb
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(foreground, background):
    first, second = _luminance(foreground), _luminance(background)
    hi, lo = max(first, second), min(first, second)
    return (hi + 0.05) / (lo + 0.05)


def assert_contrast_pairs_meet_aa(css):
    root = re.search(r":root\s*\{(.*?)\}", css, re.S)
    assert root, "no :root block in style.css"
    variables = dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})", root.group(1)))
    pairs = []
    result = _rule(css, ".trie-result.notfound")
    pairs.append((".trie-result.notfound", _property(result, "color"),
                  _property(result, "background")))
    node_circle = _rule(css, ".trie-node.notfound circle")
    node_text = _rule(css, ".trie-node.notfound text")
    pairs.append((".trie-node.notfound text", _property(node_text, "fill"),
                  _property(node_circle, "fill")))
    for label, foreground, background in pairs[:2]:
        assert background == EXPECTED_NOTFOUND_BG, (
            f"{label} background changed to {background} "
            f"(expected {EXPECTED_NOTFOUND_BG}); only the text colour may darken"
        )
    pairs.append((".demo-error", _property(_rule(css, ".demo-error"), "color"),
                  variables.get("--surface", "#FFFFFF").upper()))
    failures = []
    for label, foreground, background in pairs:
        ratio = contrast_ratio(foreground, background)
        if ratio < 4.5:
            failures.append(f"{label} {foreground} on {background}: {ratio:.2f}:1 < 4.5:1")
    assert not failures, "\n".join(failures)


def test_notfound_and_demo_error_meet_wcag_aa():
    assert_contrast_pairs_meet_aa(CSS_PATH.read_text(encoding="utf-8"))


def test_contrast_check_detects_old_notfound_colour():
    """The original #B3432B on #F4E2DC (4.46:1) must be rejected."""
    css = CSS_PATH.read_text(encoding="utf-8")
    tampered = re.sub(
        r"(\.trie-result\.notfound\{[^}]*?color:)#[0-9A-Fa-f]{6}",
        rf"\g<1>{OLD_NOTFOUND_FG}", css)
    tampered = re.sub(
        r"(\.trie-node\.notfound text\{[^}]*?fill:)#[0-9A-Fa-f]{6}",
        rf"\g<1>{OLD_NOTFOUND_FG}", tampered)
    try:
        assert_contrast_pairs_meet_aa(tampered)
    except AssertionError:
        pass
    else:
        raise AssertionError("check accepted the failing #B3432B notfound colour")
    # The real stylesheet remains untouched by the tampered copy.
    assert_contrast_pairs_meet_aa(css)
