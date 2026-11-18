"""Offline tests for Phase 21 local operational artifacts."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

registry = json.loads((ROOT / "operations/phase-21/service-registry.json").read_text(encoding="utf-8"))
assert {service["id"] for service in registry["services"]} == {"sgai-web-nginx", "sgai-db-postgres", "sgai-monitoring-logging", "sgai-monitoring-prometheus", "sgai-ml-demo"}  # Phase 21.24 adds the MON01 logging entry; Phase 21.29 adds the MON01 prometheus entry
assert all("fitlog" not in json.dumps(service).lower() for service in registry["services"])

status = json.loads((ROOT / "web/nginx/html/data/phase-21-status.json").read_text(encoding="utf-8"))
assert status["warning"] == "Static snapshot; not live telemetry."
assert any(item["status"] == "HEALTHY" for item in status["services"])

for name in ["phase-21-predeployment-audit.md", "phase-21-final-report.md", "phase-21-rollback-guide.md", "phase-21-evidence-index.md"]:
    assert (ROOT / "docs/operations" / name).is_file()

result = subprocess.run([sys.executable, "test_demo.py"], cwd=ROOT / "ai/phase-21-demo", capture_output=True, text=True, check=False)
assert result.returncode == 0, result.stdout + result.stderr
assert "PASS Phase 21" in result.stdout
print("PASS Phase 21 offline operational artifact validation")
