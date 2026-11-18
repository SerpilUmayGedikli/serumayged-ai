"""Phase 21.33 operations portal extension checks (static, offline, standard library only).

Reads web/nginx/html/index.html and data/phase-21-status.json. Writes nothing.
The label list is fixed to CLAUDE.md section 7 (copied here, not read at runtime, so a clean clone can run the test).
"""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML_DIR = ROOT / "web" / "nginx" / "html"
HTML = (HTML_DIR / "index.html").read_text(encoding="utf-8")
DATA = json.loads((HTML_DIR / "data" / "phase-21-status.json").read_text(encoding="utf-8"))

# CLAUDE.md bölüm 7 labels, excluding the two that are not listed on this page (see glossary note).
SECTION7_ALLOWED = {
    "DESIGNED", "PLANNED", "IMPLEMENTED", "STATICALLY_VALIDATED", "TESTED_WITH_FIXTURES", "LAB_VERIFIED",
    "RUNTIME_PARTIAL", "PIPELINE_PARTIAL", "LAB_PARTIAL", "NOT_RUN", "NOT_VERIFIED", "BLOCKED",
    "BLOCKED_RESOURCE_LIMIT", "BLOCKED_DEPENDENCY",
}
EXISTING_SENTENCE = "No phase is DEPLOYED"  # present in the phases section since Phase 21.2; allowed by test_frontend.py


class Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_dt = False
        self.dts: list[str] = []
        self.current_dt = ""
        self.rows: list[list[str]] = []
        self.in_table_body = False
        self.in_cell = False
        self.row: list[str] = []
        self.cell = ""
        self.table_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "dt":
            self.in_dt, self.current_dt = True, ""
        if tag == "table" and attrs.get("class") == "lab-table":
            self.table_depth = 1
        elif self.table_depth and tag == "table":
            self.table_depth += 1
        if self.table_depth and tag == "tbody":
            self.in_table_body = True
        if self.in_table_body and tag == "tr":
            self.row = []
        if self.in_table_body and tag in ("td", "th"):
            self.in_cell, self.cell = True, ""

    def handle_endtag(self, tag):
        if tag == "dt":
            self.dts.append(self.current_dt.strip())
            self.in_dt = False
        if self.in_table_body and tag in ("td", "th"):
            self.in_cell = False
            self.row.append(self.cell.strip())
        if self.in_table_body and tag == "tr":
            self.rows.append(self.row)
        if tag == "tbody":
            self.in_table_body = False
        if tag == "table" and self.table_depth:
            self.table_depth -= 1

    def handle_data(self, data):
        if self.in_dt:
            self.current_dt += data
        if self.in_cell:
            self.cell += data


parser = Collector()
parser.feed(HTML)

# ---------------------------------------------------------------- corporate identity
for needle in ("SERUMAYGED AI Technologies", "Sınırların Ötesinde Zekâ", "Intelligence Beyond Boundaries",
               "Kurgusal eğitim laboratuvarı", "Serpil Umay Gedikli", "Ankara, Türkiye", "30 çalışan"):
    assert needle in HTML, f"identity text missing: {needle}"
for dept in ("AI Research &amp; Development", "Infrastructure &amp; Systems", "Network &amp; Cybersecurity",
             "DevOps &amp; Cloud Engineering", "Data &amp; Database Engineering"):
    assert dept in HTML, f"department missing: {dept}"
print("PASS corporate identity: name, slogan (TR/EN), fictional warning, owner, centre, 30 employees, 5 departments")

# ---------------------------------------------------------------- laboratory evidence table
assert len(parser.rows) == 4, f"lab table must have 4 rows, got {len(parser.rows)}"
phases = [row[0] for row in parser.rows]
assert phases == ["21.28", "21.30", "21.31", "21.32"], phases
row_28 = parser.rows[0]
assert "LAB_VERIFIED" in row_28[2], row_28
for row in parser.rows[1:]:
    assert "STATICALLY_VALIDATED" in row[2] and "NOT_RUN" in row[2], row
    assert "RAM kapısı" in row[3], f"Bölüm B NOT_RUN must mention the RAM gate: {row}"
    assert row[4] == "kanıt belgesi yok", row
assert "docs/testing/phase-21.28-dr-drill-db01.md" in row_28[4]
assert HTML.count("Laboratuvar kanıtıdır; üretim doğrulaması değildir.") >= 4, "every lab row needs the evidence-only note"
assert "AD" in HTML and "DESIGNED" in HTML and "OPNsense" in HTML
print("PASS lab table: 4 rows; 21.28 LAB_VERIFIED with evidence doc; 21.30-21.32 Bölüm A STATICALLY_VALIDATED, Bölüm B NOT_RUN with RAM gate, no evidence doc")

# ---------------------------------------------------------------- JSON and page agree
labs = {entry["phase"]: entry for entry in DATA.get("labs", [])}
assert set(labs) == set(phases), (sorted(labs), phases)
for row in parser.rows:
    entry = labs[row[0]]
    assert entry["state"] in row[2], (row[0], entry["state"])
    if entry.get("evidence_doc"):
        assert entry["evidence_doc"] in row[4], row[0]
    else:
        assert row[4] == "kanıt belgesi yok", row[0]
assert "services" in DATA and len(DATA["services"]) == 4, "existing services block must be preserved"
print("PASS phase-21-status.json labs match the table; existing services block preserved")

# ---------------------------------------------------------------- no external resources
assert not re.search(r"""(src|href)\s*=\s*["']https?://""", HTML), "external resource reference"
for src in re.findall(r"<script\s[^>]*src=[\"']([^\"']+)", HTML):
    assert src.startswith("/") and not src.startswith("//"), f"external script: {src}"
assert not re.search(r"@import|//cdn|fonts\.googleapis|fonts\.gstatic", HTML), "external stylesheet/font"
print("PASS no external http(s) resources, scripts or stylesheets")

# ---------------------------------------------------------------- glossary is limited to CLAUDE.md section 7 labels
glossary_html = HTML.split('id="glossary"', 1)[1].split('id="phases"', 1)[0]
glossary_parser = Collector()
glossary_parser.feed(glossary_html)
glossary_labels: set[str] = set()
for term in glossary_parser.dts:
    for part in re.split(r"\s*/\s*", term):
        part = part.strip()
        if part:
            glossary_labels.add(part)
assert glossary_labels, "glossary is empty"
extra = glossary_labels - SECTION7_ALLOWED
assert not extra, f"glossary contains labels not in CLAUDE.md section 7: {sorted(extra)}"
NOTE = ("Bu portalda kullanılmayan etiketler listelenmez; tam liste <code>CLAUDE.md</code> bölüm 7'dedir. "
        "Bu sayfa hiçbir servisi yayında veya runtime doğrulanmış olarak göstermez.")
assert NOTE in glossary_html, "glossary note missing or changed"
for omitted in ("DEPLOYED", "RUNTIME_VERIFIED"):
    assert omitted not in glossary_labels, f"omitted label listed in glossary: {omitted}"
    assert not re.search(rf"\b{omitted}\b", glossary_html), f"omitted label word inside glossary section: {omitted}"
print(f"PASS glossary: {len(glossary_labels)} labels, all in CLAUDE.md section 7; note present; omitted labels absent")

# ---------------------------------------------------------------- negative: release/runtime labels never claimed
without_existing = HTML.replace(EXISTING_SENTENCE, "")
assert not re.search(r"\bRUNTIME_VERIFIED\b", without_existing), "RUNTIME_VERIFIED must not appear on this page"
assert not re.search(r"\bDEPLOYED\b", without_existing), "DEPLOYED may only appear in the existing sentence"
print("PASS RUNTIME_VERIFIED and DEPLOYED absent (existing 'No phase is DEPLOYED' sentence excepted)")

print("PASS Phase 21.33 portal extension (static)")
