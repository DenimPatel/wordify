"""Branded 404.html for unknown GitHub Pages paths (issue #83).

GitHub Pages serves the repo-root 404.html (with a 404 status) at the
*requested* URL, so at an arbitrary nested path like
/wordify/a/b/c a relative ``assets/...`` href would resolve under
/a/b/ and break. The page must therefore either use inline styling
only or reference local assets root-relative to the project
(``/wordify/...``), and its home/demo links must likewise resolve
under the /wordify/ subpath from any depth.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []  # (tag, attrs)
        self.texts = []     # (element_index, text)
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


def _local_refs(page):
    """href/src values that are not external (https:) or data: URIs."""
    refs = []
    for tag, attrs in page.elements:
        for key in ("href", "src"):
            if key in attrs:
                val = attrs[key].strip()
                if val and not re.match(r"(?:https?:|data:|#)", val):
                    refs.append((tag, key, val))
    return refs


def _failures(html):
    failures = []
    page = _Page()
    page.feed(html)

    tags = [t for t, _ in page.elements]
    if "h1" not in tags:
        failures.append("404 page must have an <h1>")
    if "main" not in tags:
        failures.append("404 page must have a <main> landmark")
    if not any(a.get("name") == "viewport" for t, a in page.elements if t == "meta"):
        failures.append("404 page must have a viewport meta")
    html_attrs = next((a for t, a in page.elements if t == "html"), {})
    if html_attrs.get("lang") != "en":
        failures.append("404 page must set lang='en' on <html>")

    title = " ".join(
        text for idx, text in page.texts if page.elements[idx][0] == "title")
    if "wordify" not in title.lower():
        failures.append(f"title must be branded (Wordify), got {title!r}")
    if "404" not in title and "not found" not in title.lower():
        failures.append(f"title must signal 404/not-found, got {title!r}")

    h1 = " ".join(
        text for idx, text in page.texts if page.elements[idx][0] == "h1")
    if "404" not in h1 and "not found" not in h1.lower():
        failures.append(f"h1 must signal 404/not-found, got {h1!r}")

    hrefs = [a["href"].strip() for t, a in page.elements
             if t == "a" and a.get("href")]
    if "/wordify/#demo" not in hrefs:
        failures.append(f"must link to /wordify/#demo, got {hrefs}")
    if "/wordify/" not in hrefs:
        failures.append(f"must link back home to /wordify/, got {hrefs}")

    # Deep-path safety: no relative local refs (assets/..., ../...).
    # Any local asset/link must be root-relative under /wordify/.
    for tag, key, val in _local_refs(page):
        if val != "/wordify/" and not val.startswith("/wordify/"):
            failures.append(
                f"<{tag} {key}={val!r}> breaks at a deep unknown path; "
                "local refs must start with /wordify/")

    # Branded, self-contained styling: inline <style> with the site
    # palette and >=44px targets (touch-target lesson, issue #90).
    style = " ".join(
        text for idx, text in page.texts if page.elements[idx][0] == "style")
    if not style:
        failures.append("404 page must carry inline <style> (no local CSS asset)")
    else:
        if "#1f6f5c" not in style.lower():
            failures.append("inline style must use the Wordify accent #1F6F5C")
        if not re.search(r"min-height\s*:\s*44px", style):
            failures.append("inline style must give links/buttons min-height:44px")
        if not re.search(r":focus-visible", style):
            failures.append("inline style must include :focus-visible outlines")
    return failures


def _read():
    path = ROOT / "404.html"
    assert path.is_file(), "404.html must exist at repo root (Pages convention)"
    return path.read_text(encoding="utf-8")


def test_404_page_exists_branded_and_links_home():
    assert not _failures(_read())


def test_404_check_rejects_relative_assets_and_missing_demo_link():
    """Mutations that break at deep paths / dead-end visitors are caught."""
    html = _read()
    relative = html.replace("/wordify/#demo", "assets/css/style.css")
    relative = relative.replace('href="/wordify/"', 'href="index.html"')
    assert _failures(relative), "check accepted relative (deep-path-unsafe) refs"
    no_demo = re.sub(r'href="/wordify/#demo"', 'href="/wordify/"', html)
    assert _failures(no_demo), "check accepted a 404 with no #demo link"
    assert not _failures(html)
