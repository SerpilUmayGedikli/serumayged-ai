"""Offline repository integration validation; intentionally performs no deployment."""
import json
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = {
    "architecture": [
        "virtualization-architecture.md", "compute-resource-management.md",
        "kubernetes-architecture.md", "ai-ml-platform-architecture.md",
        "data-platform-architecture.md", "cloud-architecture.md",
        "advanced-network-architecture.md", "security-operations-center.md",
        "platform-engineering.md", "final-enterprise-architecture.md",
        "final-deployment-roadmap.md", "final-security-review.md", "final-resource-plan.md",
    ],
    "docs/testing": [f"phase-{phase:02d}-validation.md" for phase in range(11, 21)] + ["final-integration-validation.md"],
    "docs/training/advanced": [f"{phase:02d}-{name}.md" for phase, name in [
        (11, "virtualization"), (12, "kubernetes"), (13, "mlops"), (14, "data-platform"),
        (15, "cloud"), (16, "operations"), (17, "secops"), (18, "platform-engineering"),
        (19, "operations-portal"), (20, "final-integration"),
    ]],
}

for directory, names in REQUIRED.items():
    for name in names:
        path = ROOT / directory / name
        assert path.is_file(), f"Missing required artifact: {path.relative_to(ROOT)}"

for relative in ["virtualization/vm-inventory/logical-vms.yaml", "kubernetes/namespaces.yaml", "kubernetes/resource-quota.yaml", "kubernetes/network-policy.yaml"]:
    assert (ROOT / relative).is_file(), f"Missing configuration example: {relative}"

for relative in ["ai/ml/dataset-manifest.json", "data/pipelines/synthetic-orders.json", "data/quality/rules.json", "security/soc/event-schema.json"]:
    with (ROOT / relative).open(encoding="utf-8") as stream:
        json.load(stream)

manifest = json.loads((ROOT / "ai/ml/dataset-manifest.json").read_text(encoding="utf-8"))
assert manifest["classification"] == "synthetic" and manifest["contains_pii"] is False

portal = (ROOT / "web/nginx/html/index.html").read_text(encoding="utf-8")
script = (ROOT / "web/nginx/html/assets/site.js").read_text(encoding="utf-8")
assert 'id="portal"' in portal and 'id="portal-search"' in portal
assert "data-portal-card" in portal and "querySelector('#portal-search')" in script
assert "not a live SOC" in portal

for source in [ROOT / "ai/ml/evaluate.py", ROOT / "development/common.py"]:
    py_compile.compile(str(source), doraise=True)

print("PASS final static integration validation")
