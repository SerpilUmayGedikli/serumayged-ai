# Final Audit Validation

**Date:** 2026-11-09 · **Environment:** Windows 11 Home 10.0.26300, Python 3.12.2, Node v22.13.0, Docker client 28.3.2 (engine stopped), Firefox 137.0 (earlier session)
**Report:** [../project/final-audit-report.md](../project/final-audit-report.md) · **Matrix:** [../project/deployment-readiness-matrix.md](../project/deployment-readiness-matrix.md)

Method: the working tree (including ignored files, excluding `.git` and caches) was copied to the session scratch directory and every check ran there, so the repository was not modified (the demo test regenerates its artifacts in the copy only). A second run used a fresh `git clone` of the only commit (`278d1e3`) to reproduce what a new checkout or CI would see. Results are `PASS`, `FAIL`, `NOT_RUN` or `BLOCKED`.

## 1. Executable tests - working tree copy

| Test | Result |
|---|---|
| `tests/final_validation.py` (the CI integration test) | PASS |
| `tests/phase-04/test_web_static.py` | PASS |
| `tests/phase-04/test_web_ui.py` | PASS |
| `tests/phase_05_database/test_database_design.py` | PASS |
| `tests/phase_06_identity/test_identity_design.py` | PASS |
| `tests/phase_07_monitoring/test_monitoring.py` | PASS |
| `tests/phase_08_backup/test_backup.py` | PASS |
| `tests/phase_09_automation/test_automation.py` | PASS |
| `tests/phase_10_security/test_security.py` | PASS |
| `tests/phase_21/test_frontend.py` | PASS |
| `tests/phase_21/test_frontend_a11y.py` (untracked file) | PASS |
| `tests/phase_21/test_operational.py` (trains the synthetic model in the copy) | PASS |
| `network/tests/test_validate_network_plan.py` | PASS |
| `network/tools/validate_network_plan.py` | PASS (`VALID`) |
| `identity/tools/validate_identity_plan.py` | PASS (`VALID`) |
| `backup/tools/validate_backup_plan.py` | PASS (`VALID`) |
| `monitoring/tools/validate_monitoring.py` | PASS (`VALID`) |
| `automation/security/validate_security.py` | PASS (`VALID`) |
| `database/tools/validate_database_design.py` | PASS (`VALID`) |

19 of 19 PASS.

## 2. Clean-clone run (committed state only)

| Test | Result | Cause |
|---|---|---|
| `tests/final_validation.py` | **FAIL** | `FileNotFoundError: data/pipelines/synthetic-orders.json` |
| `tests/phase_21/test_frontend.py` | **FAIL** | `missing file /data/phase-21-status.json` |
| `tests/phase_21/test_operational.py` | **FAIL** | `FileNotFoundError: web/nginx/html/data/phase-21-status.json` |
| `tests/phase-04/*`, phase 05-10 tests | PASS | |

Root cause: `.gitignore` rule `data/` (line 33) ignores both the repo-root `data/` directory and `web/nginx/html/data/`. Verified with `git check-ignore -v`. The one CI job `offline-validation.yml` runs `final_validation.py`, so it would fail on the first push (no remote exists, so it has never run). The test added during the frontend audit was not in the commit and was not part of this run.

## 3. Static checks

| Check | Scope | Result |
|---|---|---|
| `py_compile` | 28 Python files | PASS |
| `bash -n` | 24 shell scripts | PASS (syntax only; `shellcheck` not installed -> `NOT_RUN`) |
| PowerShell AST parse | 7 `.ps1` files | PASS |
| YAML `safe_load_all` | 15 files (Compose, Kubernetes, Ansible, monitoring, workflows, detection rule, VM inventory) | PASS |
| JSON parse | 17 files (includes the ignored `data/` and portal evidence JSON) | PASS |
| `docker compose config -q` (web, database with placeholder password env var set for the process only, monitoring) | 3 files | PASS (client-side only; no daemon contacted) |
| `node --check web/nginx/html/assets/site.js` | portal script | PASS (ran in the previous audit step; unchanged since) |
| Markdown links | 346 `.md` files | PASS: 0 broken links; 38 backticked bare file names are not resolvable paths (informational) |
| Line endings | index vs working tree | index 461 LF + 4 binary-or-empty; working tree has 6 CRLF files (autocrlf); no `.gitattributes` |

## 4. Security and secret scans

| Check | Result |
|---|---|
| Secret patterns (AWS keys, GitHub tokens, `sk-` keys, Slack tokens, JWTs, private-key headers, quoted `password/secret/api_key/token` assignments) over every text file including ignored ones | PASS - no hits |
| Sensitive file names (`.env`, `.pem`, `.key`, `.pfx`, `id_rsa`, `.db`, `.sqlite`, `.dump`, `.bak`) | PASS - none in the tree (only `*.env.example`) |
| Compose review: no `:latest`, no `privileged`, no Docker socket mount, only one published port (`127.0.0.1:8088`) | PASS |
| Compose review: `cap_drop` on web and database only; monitoring has none; Grafana default credentials | finding S2 |
| Container image / dependency vulnerability scan | `NOT_RUN` (no scanner installed) |
| Real Nginx header delivery (CSP, XFO, nosniff, referrer) | `NOT_RUN` |
| Supabase / `fitlog` | not referenced or touched; Docker server inventory was not read |

## 5. Frontend final state - evidence classification

| Item | Evidence | Class |
|---|---|---|
| HTML structure, ids, anchors, assets, honesty rules, CSP-compatible markup | `test_frontend.py` | PASS (static) |
| Accessibility rules and text-colour contrast | `test_frontend_a11y.py` (13 colours >= 4.5:1) plus browser contrast measurement (0 failures) | PASS (static + browser) |
| Search, filters, drawer focus, Escape, Tab wrap, aria-current | script-driven checks in the built-in Chromium pane | PASS (synthetic events, not native key traversal) |
| Responsive 375 / 768 / 1440 / 1540 / 1920 px | Chromium viewport emulation: no overflow, no clipping | PASS |
| Firefox 137 | headless screenshots at the five widths, layout reviewed | PASS for layout only; **JavaScript in Firefox `NOT_RUN`** |
| Safari | not available on this host | `NOT_RUN` |
| Screen readers (NVDA/JAWS/VoiceOver), axe, Lighthouse, forced-colors | not available/installed | `NOT_RUN` |
| CSP | a temporary Python server replayed the four header values from `security-headers.conf`; 0 violations, 0 console errors | **simulation only** - not evidence of what Nginx will send |
| Real Nginx CSP | requires a started Nginx | `NOT_RUN` |
| Non-running services labelled | no `RUNNING`/`ONLINE`/`DEPLOYED` text; only `sgai-ml-demo` is `HEALTHY`, always "local test" | PASS (test + review) |
| Resource indicators | recorded snapshot labelled `RECORDED SNAPSHOT`; only RAM has a bar; CPU utilisation/GPU `NOT_RUN`; no charts | PASS; note the 460 MiB value is superseded by this audit's 768 MiB reading (label says recorded) |

## 6. Read-only environment checks

| Check | Result |
|---|---|
| RAM, disk, CPU (`resource-monitor.py` and CIM) | PASS - 768 MiB available, 147,105 MiB disk free, 20 logical CPUs |
| GPU (`nvidia-smi`) | PASS - RTX 3050 Laptop, 4096 MiB total, 3962 MiB free |
| Docker client | PASS - 28.3.2 |
| Docker engine / inventory | **BLOCKED** - engine not running (`dockerDesktopLinuxEngine` pipe missing) |
| WSL list | PASS - readable: three distros, all `Stopped`; no distro started |
| Port listening checks (8088, 8080, 5432, 9090, 3000, 3100, 5000, 8000) | PASS - none listening |
| `deployment-readiness.py` | PASS - web/db `AWAITING_APPROVAL`, ml demo `READY_FOR_SAFE_LOCAL_TEST`, no port conflicts |
| Tool inventory | nginx, psql, restic, borg, ansible, k3s, helm, kind, mlflow, VirtualBox/VMware absent |

## 7. NOT_RUN and BLOCKED summary

`NOT_RUN`: Docker image pull/container/network/volume; Nginx `-t` and serving; PostgreSQL; Prometheus/Grafana/Loki; backup/restore; Ansible; AD/LDAP/DNS; hypervisor/VM; k3s/`kubectl` dry-run; MLflow; Uvicorn; vulnerability scans; `shellcheck`; Phase 01 bash test scripts (not re-run); Firefox JavaScript; Safari; screen readers; CI (no remote).
`BLOCKED`: Docker engine inventory (engine stopped).

## 8. Reproduction

```bash
git clone <repo> fresh && cd fresh
python tests/final_validation.py   # FAIL until the ignored data files are committed
```

Commands for the working-tree checks are the ones listed in `.github/workflows/*.yml` plus the test entry points in section 1; all are offline and read-only.
