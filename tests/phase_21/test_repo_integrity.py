"""Offline Phase 21.5 regression test for audit finding C1 (required files hidden by .gitignore).

Every repository-relative file path literal found in the test suite must exist and must not be git-ignored,
otherwise a clean clone/CI checkout fails although the working tree passes. Local runtime data must stay ignored.
Needs a git work tree for the ignore checks (CI and normal clones have one); without .git only existence is checked.
"""
from __future__ import annotations

import ast
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH_RE = re.compile(r"^[A-Za-z0-9_.\-]+(/[A-Za-z0-9_.\-]+)+\.(json|md|py|ya?ml|html|css|js|conf|sh|ps1|toml)$")
HAS_GIT = (ROOT / ".git").exists()


def ignored(path: str) -> bool:
    """True when git would ignore `path` (exit 0 of check-ignore)."""
    return subprocess.run(["git", "check-ignore", "-q", "--", path], cwd=ROOT).returncode == 0


# 1) paths literally used by the tests
required: dict[str, set[str]] = {}
suite = [f for f in sorted((ROOT / "tests").rglob("*.py")) + sorted((ROOT / "network/tests").glob("*.py")) if f.name != Path(__file__).name]
for test in suite:
    tree = ast.parse(test.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and PATH_RE.match(node.value):
            if node.value.startswith(("web/nginx/", "docs/", "architecture/", "data/", "ai/", "operations/", "security/",
                                      "kubernetes/", "virtualization/", "docker/", "database/", "network/", "monitoring/",
                                      "identity/", "backup/", "automation/", "development/", "tests/", "linux/")):
                required.setdefault(node.value, set()).add(test.name)
assert len(suite) < 5 or len(required) > 10, "path extraction found too little; the test itself is broken"

problems = []
for rel, users in sorted(required.items()):
    # `test_*.py` strings that only appear inside assertion messages or generated names are ignored if absent everywhere
    path = ROOT / rel
    if not path.exists():
        # paths created at run time by tests (artifacts) are not repository files
        if "artifacts/" in rel or "__pycache__" in rel:
            continue
        problems.append(f"missing: {rel} (used by {sorted(users)})")
    elif HAS_GIT and ignored(rel):
        problems.append(f"IGNORED by .gitignore: {rel} (used by {sorted(users)})")

# 2) the four files fixed by C1 are named explicitly so that they cannot silently drop out of the scan above
EXPLICIT = ["data/README.md", "data/pipelines/synthetic-orders.json", "data/quality/rules.json",
            "web/nginx/html/data/phase-21-status.json"]
for rel in EXPLICIT:
    if not (ROOT / rel).is_file():
        problems.append(f"missing: {rel}")
    elif HAS_GIT and ignored(rel):
        problems.append(f"IGNORED by .gitignore: {rel}")
assert not problems, "\n".join(problems)

# 3) runtime/real data must stay ignored (guards against widening the allow-list)
if HAS_GIT:
    must_ignore = ["data/raw/orders.csv", "data/pipelines/real-orders.csv", "data/pipelines/extra.json", "data/quality/other.json",
                   "data/new.json", "web/nginx/html/data/private.json", "ai/phase-21-demo/artifacts/synthetic-classifier.joblib",
                   "ai/phase-21-demo/artifacts/evaluation.json", "model.pkl", "weights.pt", "datasets/raw/x.csv", "x.parquet",
                   "database/data/pgdata/base", ".env", "secrets/key.txt"]
    leaks = [p for p in must_ignore if not ignored(p)]
    assert not leaks, f"expected to be ignored but are not: {leaks}"

print(f"PASS Phase 21.5 C1 repository integrity: {len(required)} test-referenced paths exist and are not ignored"
      + ("" if HAS_GIT else " (no .git: ignore checks skipped)"))
