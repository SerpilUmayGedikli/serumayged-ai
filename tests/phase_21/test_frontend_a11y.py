"""Offline Phase 21.3 accessibility checks for the static portal.

Static only: no server, container or browser. Complements test_frontend.py; contrast
is computed from the CSS colour tokens against the darkest/lightest panel backgrounds.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML_DIR = ROOT / "web/nginx/html"
html = (HTML_DIR / "index.html").read_text(encoding="utf-8")
css = (HTML_DIR / "assets/site.css").read_text(encoding="utf-8")
js = (HTML_DIR / "assets/site.js").read_text(encoding="utf-8")


class Audit(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lang = None
        self.title = ""
        self.in_title = False
        self.viewport = ""
        self.headings: list[int] = []
        self.ids: set[str] = set()
        self.refs: list[tuple[str, str]] = []
        self.unnamed_sections: list[str] = []
        self.inputs: list[dict] = []
        self.buttons: list[dict] = []
        self.label_stack = 0
        self.role_img: list[str] = []
        self.meters: list[dict] = []
        self.main_attrs: dict = {}
        self.stack: list[tuple[str, dict, list[str]]] = []
        self.link_texts: list[tuple[dict, str]] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "title":
            self.in_title = True
        if tag == "meta" and a.get("name") == "viewport":
            self.viewport = a.get("content", "")
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if "id" in a:
            self.ids.add(a["id"])
        for attr in ("aria-controls", "aria-labelledby"):
            if attr in a:
                self.refs.append((attr, a[attr]))
        if tag == "section" and not (a.get("aria-label") or a.get("aria-labelledby")):
            self.unnamed_sections.append(a.get("id", a.get("class", "?")))
        if tag == "main":
            self.main_attrs = a
        if tag == "label":
            self.label_stack += 1
        if tag == "input":
            self.inputs.append({**a, "_in_label": self.label_stack > 0})
        if a.get("role") == "img":
            self.role_img.append(a.get("class", tag))
        if "meter" in (a.get("class") or "").split():
            self.meters.append(a)
        self.stack.append((tag, a, []))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "label":
            self.label_stack -= 1
        while self.stack:
            t, a, text = self.stack.pop()
            if t == tag:
                joined = " ".join("".join(text).split())
                if tag == "button":
                    self.buttons.append({**a, "_text": joined})
                if tag == "a":
                    self.link_texts.append((a, joined))
                if self.stack:
                    self.stack[-1][2].append(joined + " ")
                break

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.stack:
            self.stack[-1][2].append(data)


p = Audit()
p.feed(html)

# Document basics
assert p.lang == "en" and p.title.strip()
assert "user-scalable=no" not in p.viewport and "maximum-scale" not in p.viewport  # zoom must stay possible
assert p.main_attrs.get("id") == "main-content" and p.main_attrs.get("tabindex") == "-1"  # skip-link target
assert 'class="skip-link" href="#main-content"' in html

# Headings: one h1, no skipped levels, first heading is the h1
assert p.headings[0] == 1 and p.headings.count(1) == 1
for before, after in zip(p.headings, p.headings[1:]):
    assert after - before <= 1, f"heading level jumps {before}->{after}"

# Landmarks and names
assert not p.unnamed_sections, p.unnamed_sections
for tag in ("<aside", "<nav", "<header", "<main", "<footer"):
    assert tag in html, tag
for _, target in p.refs:
    assert target in p.ids, f"dangling aria reference {target}"

# Forms: every input has a programmatic label; buttons are typed and named
for field in p.inputs:
    assert field.get("aria-label") or field["_in_label"], f"unlabelled input {field}"
for button in p.buttons:
    assert button.get("type") == "button", f"button without type: {button}"
    assert button["_text"] or button.get("aria-label"), f"unnamed button {button}"
for attrs, text in p.link_texts:
    if "href" in attrs:
        assert text or attrs.get("aria-label"), f"empty link {attrs}"
assert re.search(r'<label class="global-search">.*?<span class="sr-only">Search servers and services</span>', html, re.S)

# Roles and live regions
assert not p.role_img, "role=img would hide the text it contains"
assert all(m.get("aria-hidden") == "true" for m in p.meters), "decorative meters must be aria-hidden"
assert re.search(r'id="search-status"[^>]*role="status"[^>]*aria-live="polite"[^>]*></p>', html)  # always in DOM, empty until used
assert 'aria-pressed="true"' in html and 'role="group"' in html
assert '<noscript><a class="noscript-menu" href="#nav-links">' in html  # menu still reachable without JS

# Keyboard / focus behaviour present in CSS and JS
assert re.search(r"(^|[}\s,])a:focus-visible", css) and ".side-nav a:focus-visible,.side-footer a:focus-visible{outline:2px solid" in css
assert ".sidebar:not(.open){visibility:hidden" in css, "closed mobile drawer must leave the tab order"
assert "@media(prefers-reduced-motion:reduce)" in css and "animation:none!important" in css
assert ".search-status:empty{position:absolute" in css and ".sr-only{" in css
for needle in ("Escape", "'Tab'", "aria-expanded", "aria-current", "focusDrawer", "matchMedia", "classList.add('js')"):
    assert needle in js, needle
assert "outline:none" not in css.replace(" ", "")  # no blanket focus-ring removal

# Colour contrast of every declared text colour against the darkest and lightest panel backgrounds
def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def ratio(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


BACKGROUNDS = ["#07111f", "#0b1728", "#091729", "#122841"]  # page, surface, sidebar, lightest card gradient stop
ON_LIGHT = {"#031421", "#000", "#fff"}  # used on cyan buttons / skip link, checked separately
colors = {c.lower() for c in re.findall(r"(?<![-\w])color:(#[0-9a-fA-F]{3,6})", css)} - ON_LIGHT
assert colors
for color in sorted(colors):
    worst = min(ratio(color, bg) for bg in BACKGROUNDS)
    assert worst >= 4.5, f"{color} contrast {worst:.2f} < 4.5"
assert ratio("#031421", "#42d9df") >= 4.5  # primary button / active chip text
print(f"PASS Phase 21.3 accessibility static checks ({len(colors)} text colours >= 4.5:1)")
