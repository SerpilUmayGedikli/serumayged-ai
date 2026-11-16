# Phase 21 Execution Tracker

## Current phase

Phase 21 is **IN_PROGRESS**; independent local evidence is complete, while deployment-dependent steps await approval or are resource-blocked.

## Completed steps

- 21.0 read-only audit; see `docs/operations/phase-21-predeployment-audit.md`.
- 21.1 resource monitor, registry and readiness checker created/executed.
- 21.7 synthetic scikit-learn model trained; artifact, metrics and FastAPI handler validation passed.
- 21.8–21.9 file-level platform/security validation and portal evidence update completed.
- Frontend: operations portal (`web/nginx/html`) completed and audited - 11-server catalogue, monitoring/AI-ML/phase sections, search and filters (committed as `278d1e3`); accessibility, contrast, responsive (375-1920 px), Firefox layout and CSP-compatibility audit done 2026-11-09. Evidence: `docs/operations/phase-21-frontend-implementation.md`, `docs/testing/phase-21-frontend-validation.md`. (This is not the 21.3 database deployment step, which stays `AWAITING_APPROVAL`.)

- 21.7 (user-numbered) PostgreSQL and monitoring configuration remediation (audit H2/H3): Compose, Prometheus, Grafana provisioning and tests changed; statically validated only. See `docs/operations/phase-21.7-db-monitoring-configuration.md`.

## Service health

| Service | State |
|---|---|
| SGAI-AI01 demo | HEALTHY (batch/handler test) |
| SGAI-WEB01 | AWAITING_APPROVAL |
| SGAI-DB01 | AWAITING_APPROVAL |
| SGAI-MON01 | BLOCKED_RESOURCE_LIMIT |
| SGAI-BKP01 | NOT_RUN |

## Required approvals

Explicit approval is required before Docker image pull/container/network/volume/host-port operations for SGAI-WEB01 or SGAI-DB01. Monitoring additionally requires adequate RAM headroom. A localhost-bound Uvicorn runtime and any Restic repository/backup test also need scoped approval.

## Tests

PASS (frontend, 2026-11-09): 12 test files incl. new `tests/phase_21/test_frontend.py` and `test_frontend_a11y.py`; `node --check`; CSS/Python/bash checks; browser checks at 375/768/1440/1540/1920 px; Firefox 137 layout screenshots; CSP simulation with 0 violations.  
PASS: resource snapshot; readiness assessment; synthetic ML training/API handler test; Phase 21 operational artifact validation; final static integration validation; prior discovered Python regression suite.  
NOT_RUN: real Nginx `nginx -t`/response headers (CSP unverified), Safari, Firefox JavaScript, screen reader and axe/Lighthouse checks; Docker deployment/health/log tests; database tests; monitoring; real backup/restore; WSL inventory; Kubernetes/hypervisor; security scans.

## Deployment prerequisite found by the frontend audit

Nginx `default.conf` returns 444 for unknown Host headers: when SGAI-WEB01 is eventually approved, requests to `127.0.0.1:8088` need `Host: web.ad.serumayged.test`. Not changed in this task.

## Next action

Obtain explicit approval for the narrow SGAI-WEB01 localhost-only Docker deployment only after a fresh resource and visible Docker inventory check. Do not deploy database/monitoring concurrently.
