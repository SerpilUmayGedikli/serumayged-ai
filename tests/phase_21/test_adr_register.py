"""Offline consistency test for the ADR numbering standard, ADR statuses and release/status documents (Phase 21.10).

Static only. It checks documents against each other; it does not verify any decision's correctness, any real network,
or any hosting account (none exists).
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADR_DIR = ROOT / "architecture/architecture-decisions"


def text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


register = text("architecture/architecture-decisions/architecture-decision-register.md")
index = text("architecture/architecture-decisions/README.md")
STATUSES = {"PROPOSED", "NEEDS_USER_APPROVAL", "APPROVED", "REJECTED", "SUPERSEDED"}

# --- numbering standard: legacy ids keep their files, new ids are ADR-<scope>-<nnn> and sequential ------------------
legacy = sorted(p.name for p in ADR_DIR.glob("ADR-0*.md"))
assert legacy == ["ADR-006-zero-budget-deployment.md", "ADR-007-hybrid-ai-compute.md"], legacy
ids = re.findall(r"^\| (ADR-P21-\d{3}) \|", register.split("## 2.")[0], re.M)
# Phase 21.24 adds ADR-P21-012 (logging pipeline); Phase 21.27 adds ADR-P21-013 (ontology); ids must stay sequential without reuse.
assert ids == [f"ADR-P21-{n:03d}" for n in range(1, 14)], f"ids must be sequential 001..013 without reuse: {ids}"
for adr in ids:
    assert re.search(rf"^## \d+\. {adr} - ", register, re.M), f"{adr} has no section heading in the register"

# --- statuses: register summary table == README index; labels from the allowed set ---------------------------------------
reg_status = {}
for line in register.split("## 2.")[0].splitlines():
    m = re.match(r"^\| (ADR-P21-\d{3}) \|.*\| ((?:\*\*)?[A-Z_]+(?:\*\*)?)[^|]*\|$", line)
    if m:
        reg_status[m.group(1)] = m.group(2).strip("*")
assert set(reg_status) == set(ids), reg_status
assert set(reg_status.values()) <= STATUSES, reg_status
idx_status = {}
for line in index.splitlines():
    m = re.match(r"^\| (ADR-[A-Z0-9-]+) \| [^|]+ \| ([A-Z_]+)[^|]*\|", line)
    if m:
        idx_status[m.group(1)] = m.group(2)
assert set(idx_status) == set(ids) | {"ADR-006", "ADR-007"}, idx_status
for adr in ids:
    assert idx_status[adr] == reg_status[adr], f"{adr}: README index says {idx_status[adr]}, register says {reg_status[adr]}"
# ADR-P21-010 and ADR-P21-011 were NEEDS_USER_APPROVAL until the owner approved them on 2026-12-01.
assert reg_status["ADR-P21-010"] == "APPROVED" and reg_status["ADR-P21-011"] == "APPROVED"
assert all(reg_status[f"ADR-P21-{n:03d}"] == "APPROVED" for n in range(1, 10))

# --- APPROVED only with explicit approval evidence in the record --------------------------------------------------------------
sections = re.split(r"^## (?=\d+\. ADR-P21-)", register, flags=re.M)[1:]
by_id = {re.match(r"\d+\. (ADR-P21-\d{3})", s).group(1): s for s in sections}
assert set(by_id) == set(ids)
for adr, body in by_id.items():
    if reg_status[adr] == "APPROVED":
        assert re.search(r"APPROVED by the owner on 20\d\d-\d\d-\d\d", body), f"{adr} is APPROVED without an explicit dated approval statement"
    else:
        assert "NEEDS_USER_APPROVAL" in body and "APPROVED by the owner" not in body, f"{adr} must not carry an approval"
assert "Approval log (owner, 2026-11-16" in register

# --- every ADR reference in the repository points at an existing record ----------------------------------------------------------
known = set(ids) | {"ADR-006", "ADR-007"}
files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
unknown = []
for rel in (f for f in files if f.endswith((".md", ".py", ".yaml", ".yml", ".json", ".html")) and not f.startswith("docs/training/")):
    if rel == "tests/phase_21/test_adr_register.py":
        continue
    for line in (ROOT / rel).read_text(encoding="utf-8", errors="replace").splitlines():
        if "never written" in line or "ADR-001 ... ADR-009" in line:
            continue  # explanatory sentences about the legacy gap
        for ref in re.findall(r"ADR-(?:P\d+-)?\d{1,3}", line):
            if ref not in known:
                unknown.append((rel, ref))
assert not unknown, f"references to non-existent ADR ids: {unknown[:5]}"

# --- other documents agree with the register -----------------------------------------------------------------------------------------
fw = text("architecture/firewall-policy.md")
assert "ADR-P21-010" in fw and "APPROVED" in fw and "not an active rule" in fw
status_doc = text("docs/project/project-status.md")
assert "ADR-P21-010" in status_doc and "ADR-P21-011" in status_doc and "no remote" in status_doc.lower()
release = text("docs/project/public-repository-readiness.md")
assert "NOT READY" in release and "ADR-P21-010" in release and "ADR-P21-011" in release
rows = re.findall(r"^\| \d+ \| [^|]+ \| ([A-Z_]+)", release.split("## 7. Public release readiness checklist")[1].split("## 8.")[0], re.M)
assert len(rows) >= 12 and set(rows) <= {"PASS", "FAIL", "PENDING", "NOT_APPLICABLE"}, rows
rel_ids = re.findall(r"^\| (REL-0\d) \|", release, re.M)
assert rel_ids == [f"REL-0{n}" for n in range(1, 8)], rel_ids
matrix = text("docs/project/deployment-readiness-matrix.md")
assert "Local infrastructure deployment readiness checklist" in matrix and "separate from the public-repository release checklist" in matrix
assert "does not replace" not in release and "local infrastructure deployment has its own checklist" in release
tracker = text("docs/project/master-execution-tracker.md")
for key in ('Consistency + public-readiness audit ("21.8")', 'Architecture decisions ("21.9"'):
    row = next(l for l in tracker.splitlines() if l.startswith(f"| {key}"))
    assert "uncommitted" not in row.lower(), f"stale 'uncommitted' in tracker row: {key}"
readme = text("README.md")
assert "local only" in readme and "public-repository-readiness.md" in readme

# nothing is claimed to be deployed or published
for doc in (status_doc, release, readme):
    assert not re.search(r"(?i)\b(repository|repo)\b[^.|\n]{0,20}\b(is|has been)\b (now )?(public|published)\b", doc)
print("PASS Phase 21.10 ADR numbering, status and release-document consistency (static)")
