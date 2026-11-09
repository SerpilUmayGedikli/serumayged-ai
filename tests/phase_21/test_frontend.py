"""Offline Phase 21.2 portal checks: structure, links, honesty rules and CSP compatibility.

Starts no server, container or browser.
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

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Checker(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.ids: list[str] = []
        self.hrefs: list[str] = []
        self.srcs: list[str] = []
        self.inline_style = 0
        self.inline_script = 0
        self.errors: list[str] = []
        self.servers = 0
        self.statuses: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if "href" in a:
            self.hrefs.append(a["href"])
        if "src" in a:
            self.srcs.append(a["src"])
        if "style" in a:
            self.inline_style += 1
        if tag.startswith("on") or any(k.startswith("on") for k in a):
            self.errors.append(f"inline handler on <{tag}>")
        if tag == "article" and "server-card" in (a.get("class") or ""):
            self.servers += 1
        if "data-portal-card" in a:
            self.statuses.append(a.get("data-status", ""))
        if tag == "script" and "src" not in a:
            self.inline_script += 1
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unbalanced </{tag}> (open: {self.stack[-3:]})")
            if tag in self.stack:
                while self.stack and self.stack.pop() != tag:
                    pass
            return
        self.stack.pop()


p = Checker()
p.feed(html)
assert not p.errors, p.errors
assert not p.stack, f"unclosed tags: {p.stack}"
assert len(p.ids) == len(set(p.ids)), "duplicate ids"

# Every in-page anchor resolves; every local asset exists.
for href in p.hrefs:
    if href.startswith("#"):
        assert href[1:] in p.ids, f"broken anchor {href}"
    else:
        assert href.startswith("/"), f"non-local link {href}"
        assert (HTML_DIR / href.lstrip("/")).is_file(), f"missing file {href}"
for src in p.srcs:
    assert (HTML_DIR / src.lstrip("/")).is_file(), f"missing asset {src}"

# CSP default-src 'self': no inline style attributes or inline scripts, no external origins.
assert p.inline_style == 0 and p.inline_script == 0
assert not re.search(r"https?://|//cdn|@import", html + css + js)
assert "fetch(" not in js and "XMLHttpRequest" not in js and "WebSocket" not in js

# Required sections and catalogue.
for section in ["overview", "systems", "portal", "infrastructure", "architecture", "monitoring",
                "ai-research", "lab-status", "phases", "operations", "documentation"]:
    assert section in p.ids, section
assert p.servers == 11
for n in ["LNX01", "WEB01", "DB01", "MON01", "DC01", "NET01", "BKP01", "AI01", "MLO01", "CLD01", "K8S01"]:
    assert f"SGAI-{n}" in html, n
for phase in range(22):
    assert f"<b>{phase:02d}</b>" in html, phase

# Honesty rules: nothing claimed running/online; only the documented healthy demo.
assert not re.search(r"\b(RUNNING|ONLINE|DEPLOYED)\b", html.replace("No phase is DEPLOYED", ""))
assert p.statuses.count("healthy") == 2  # SGAI-AI01 server card + AI/ML domain card, both the same local demo
allowed = {"healthy", "approval", "blocked", "notrun", "validated", "designed", "planned"}
assert set(p.statuses) <= allowed, set(p.statuses) - allowed
assert "No telemetry collected" in html and "RECORDED SNAPSHOT" in html
assert "<canvas" not in html and "Math.random" not in js and "setInterval" not in js

# Filter chips map to statuses; JS wiring present.
chips = set(re.findall(r'data-filter="([a-z]+)"', html))
assert chips - {"all"} <= allowed
for hook in ["#nav-links", "#portal-search", "data-portal-card", "data-filter-group", "aria-expanded", "Escape"]:
    assert hook in js, hook

# Responsive breakpoints.
for bp in ["1180px", "900px", "760px", "620px"]:
    assert f"@media(max-width:{bp})" in css, bp
assert css.count("{") == css.count("}")
print("PASS Phase 21.2 frontend structure, links, honesty and CSP checks")
