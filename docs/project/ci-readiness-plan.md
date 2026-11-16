# CI Readiness Plan (Phase 21.9)

**Date:** 2026-11-09 · **Status: PLAN ONLY.** No workflow file was added or changed and nothing was run on GitHub Actions: the repository has no remote. The only workflows present (`.github/workflows/offline-validation.yml`, `automation-validation.yml`) have never executed.
All checks below are offline, read-only and need no Docker daemon; none requires a secret.

## 1. What CI covers today

| Workflow | Runs | Gap |
|---|---|---|
| `offline-validation` | `python tests/final_validation.py` on Python 3.12 | one script only; the Phase 21 tests, the other phase tests and the validators are not run |
| `automation-validation` | `py_compile` of `automation/python/*.py`, `bash -n` of `automation/bash/*.sh`, Phase 09 test | no `setup-python` step (relies on the runner default); covers the automation area only |

Both use `actions/checkout@v4` / `actions/setup-python@v5` pinned by tag; permissions are read-only in the first workflow and unspecified in the second.

## 2. Candidate checks

| # | Check | How (existing) | Extra dependency | Status / readiness |
|---|---|---|---|---|
| 1 | Offline test scripts: `tests/final_validation.py`; `tests/phase-04/*`; `tests/phase_05..10/*`; `tests/phase_21/*` (7 files); `network/tests/test_validate_network_plan.py` (16 files) | plain Python scripts that print `PASS ...` (not pytest); a loop over discovered files | PyYAML (two Phase 21 tests); scikit-learn, numpy, joblib, fastapi, pydantic (the operational test trains the synthetic model); `sqlparse` optional | exists; needs a dependency install step |
| 2 | Validators: network, identity, backup, monitoring, security, database | `python <tool>` returns `VALID` | none | exists |
| 3 | Static configuration tests (Nginx healthcheck, DB/monitoring Compose, repo integrity, frontend, a11y) | part of check 1 | PyYAML | exists |
| 4 | Syntax sweeps: `py_compile` (all Python), `bash -n` (all shell), PowerShell AST parse, YAML/JSON parse | one-liners used in the audits | `pwsh` for the AST check (present on hosted Ubuntu runners *(unverified here)*) | exists as commands; not yet a script in the repo |
| 5 | Compose validation: `docker compose -f <file> config --quiet` for web/database/monitoring (+ profiles) | needs only the Docker CLI and dummy values for the two required passwords | Docker CLI on the runner *(present on hosted Ubuntu runners; unverified here)* | exists as commands |
| 6 | Markdown link check (relative links, offline) | ad hoc script from the audits | none (standard library) | **not in the repo**: would be added as a script/test (needs approval) |
| 7 | Secret-pattern scan | regex scan from the audits (cloud keys, tokens, private keys, quoted passwords, `.env`/key files) | none; alternatively a third-party scanner action (pin by commit SHA) | **not in the repo**; a repo-local script avoids an external dependency |
| 8 | Architecture name/IP/VLAN consistency (DNS records vs JSON, zones vs VLAN docs, Docker network names, status labels; after the ADRs are approved also zone and flow tables) | ad hoc script from Phase 21.8 (37 checks) | none | **not in the repo**; convert to a test after ADR decisions |
| 9 | Personal-identifier scan (absolute paths, e-mail, chosen strings) | ad hoc | none | not in the repo; defined by the release decisions |

## 3. Proposed job layout (design only; not a workflow file)

| Job | Content | Trigger |
|---|---|---|
| `offline-tests` | set up Python 3.12; install the listed packages; run all test scripts and validators (checks 1-3) | push, pull request |
| `static-sweeps` | checks 4 and 5 | push, pull request |
| `hygiene` | checks 6, 7, 9 (and 8 once it is a test) | push, pull request |

Guidelines: `permissions: contents: read`; no secrets; pin third-party actions by commit SHA once the first run succeeds; set the Python version explicitly in every job; use a timeout; keep Compose checks on dummy environment values only; do not start containers; do not call external services. Hosted runners are free for public repositories; a typical run is expected to take seconds to a few minutes *(not measured)*.

## 4. Risks and unknowns for the first run

- The suite has only ever run on Windows 11 with Python 3.12 (and Git Bash). First Linux runs may reveal path, line-ending or `python` vs `python3` differences; the repository stores LF in the index, but there is no `.gitattributes`.
- `resource-monitor.py` uses `ctypes.windll` only behind a Windows check; the operational test does not call it, but this should be confirmed on Linux.
- `tests/phase_21/test_repo_integrity.py` and `test_db_monitoring_config.py` call `git`; a checkout with history/metadata (the default checkout) is sufficient.
- The operational test trains a small scikit-learn model; it is deterministic and small, but the dependency install dominates the runtime.
- Tests are mostly static: green CI means "consistent and parseable", not "works at runtime". README and status documents already say so; CI output should not be described as deployment evidence.
- Compose `config` without the daemon was verified locally with the same Docker CLI version family; behaviour on the runner's version is unverified.

## 5. Phased rollout (each step needs approval)

1. **No new files:** extend the existing workflow to install the packages and run the full test loop and validators (checks 1-3).
2. **New small scripts** under `tests/` or a tooling folder: Markdown link check, secret/identifier scan, syntax sweeps (checks 4, 6, 7, 9).
3. **Consistency test** (check 8) once ADR-P21-001...009 are decided, so that the test encodes decided facts rather than open questions.
4. After the remote exists (private first): run, fix first-run issues, then pin actions by SHA and add branch protection if desired.

## 6. Out of scope for this plan

Deployment pipelines, container builds or pushes, image scanning that needs pulls, runtime tests of PostgreSQL/Prometheus/Grafana/Loki/Nginx, and anything requiring credentials.
