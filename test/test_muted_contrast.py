"""WCAG AA contrast for the --muted text colour (issue #86).

--muted styles small text (demo hints, 11px 'Best match' labels,
footer), so it must reach 4.5:1 against every background it sits on:
--bg, --surface and --bg-alt. The backgrounds themselves must not be
lightened to cheat the ratio (only the muted token may change).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "assets/css/style.css"
EXPECTED_BACKGROUNDS = {
    "--bg": "#FAFAF8",
    "--surface": "#FFFFFF",
    "--bg-alt": "#F1F0EB",
}


def _variables(css):
    root = re.search(r":root\s*\{(.*?)\}", css, re.S)
    assert root, "no :root block in style.css"
    return dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})", root.group(1)))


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


def assert_muted_meets_aa(css):
    variables = _variables(css)
    for name, expected in EXPECTED_BACKGROUNDS.items():
        assert variables.get(name, "").upper() == expected, (
            f"{name} changed to {variables.get(name)!r} (expected {expected}); "
            "only --muted may change"
        )
    muted = variables.get("--muted")
    assert muted, "--muted not defined in :root"
    failures = []
    for name, background in EXPECTED_BACKGROUNDS.items():
        ratio = contrast_ratio(muted, background)
        if ratio < 4.5:
            failures.append(f"--muted {muted} on {name} {background}: {ratio:.2f}:1 < 4.5:1")
    assert not failures, "\n".join(failures)


def test_muted_meets_wcag_aa_on_all_backgrounds():
    assert_muted_meets_aa(CSS_PATH.read_text(encoding="utf-8"))


def test_muted_contrast_check_detects_too_light_muted():
    """The original #7A7A73 must be rejected (ratios below 4.5:1)."""
    css = CSS_PATH.read_text(encoding="utf-8")
    tampered = re.sub(r"--muted\s*:\s*#[0-9A-Fa-f]{6}", "--muted: #7A7A73", css)
    try:
        assert_muted_meets_aa(tampered)
    except AssertionError:
        pass
    else:
        raise AssertionError("check accepted the failing #7A7A73 muted colour")
    # The real stylesheet remains untouched by the tampered copy.
    assert_muted_meets_aa(css)
