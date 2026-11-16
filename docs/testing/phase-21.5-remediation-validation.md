# Phase 21.5 - Critical Repository and Nginx Remediation: Validation

**Date:** 2026-11-09 · **Scope:** audit findings **C1** and **H1** only · **Source of findings:** [../project/final-audit-report.md](../project/final-audit-report.md)
**Update (Phase 21.8): C1 and H1 are now committed (`a3e28ff`, `c2a4237`) and a real clone of the final commit passed; the statements below describe the state when this record was written.**
**Result:** C1 **FIXED (uncommitted, effective on commit)** · H1 **FIXED statically (not run on a real Nginx)** · nothing deployed · nothing committed

> Naming note: "21.5" here is the user-numbered remediation task. It is unrelated to the unreported backup/restore step 21.5 in the Phase 21 record (`NOT_RUN`); see the naming-collision note in the audit report.

## 1. C1 - `.gitignore` hid required files

### Cause
`.gitignore` contained `data/`, which matches any directory named `data`, including the repo-root `data/` and `web/nginx/html/data/`. Four small, synthetic files existed locally but were never committed, so a fresh clone of `278d1e3` failed `tests/final_validation.py`, `tests/phase_21/test_frontend.py` and `tests/phase_21/test_operational.py`, and the portal's evidence link would have returned 404.

### Why each file must be in Git

| File | Size | Needed by | Why it must be tracked |
|---|---|---|---|
| `data/pipelines/synthetic-orders.json` | 142 B | `tests/final_validation.py` (parsed as JSON) | design skeleton of the Phase 14 data platform; it is *specification*, marked `synthetic` / `static-example`, no records |
| `data/quality/rules.json` | 120 B | `tests/final_validation.py` (parsed as JSON) | data-quality rules of the same skeleton (`synthetic-only`) |
| `data/README.md` | 179 B | repository map in `README.md` (`data/` row); states the folder holds only synthetic definitions | documentation of the skeleton |
| `web/nginx/html/data/phase-21-status.json` | 651 B | `tests/phase_21/test_operational.py` (reads and asserts), `test_frontend.py` (link target `/data/phase-21-status.json`), the portal page ("Open evidence JSON") | static evidence snapshot that the portal links to and that is served from the mounted html directory |

All four were inspected: no personal data, credentials, records or model content.

### Change
`.gitignore` (the only ignore edit): the `data/` line is replaced by an explicit allow-list, with the reasons written next to it.

```gitignore
**/data/*                              # everything under any data/ stays ignored ...
!/data/README.md
!/data/pipelines/
!/data/quality/
/data/pipelines/*                      # ... also inside the two re-opened skeleton folders
/data/quality/*
!/data/pipelines/synthetic-orders.json # ... except these three skeleton files
!/data/quality/rules.json
!/web/nginx/html/data/phase-21-status.json   # and the portal evidence file
```

Also added to the model/data-binary block: `*.joblib`, `*.pkl`, `*.pickle`, `*.parquet`, `*.npy`, `*.npz` (belt-and-braces; none were tracked). Existing protections are unchanged: `.env*` (except `.env.example`), keys/certificates, `datasets/raw|processed|external/`, `artifacts/`, `models/`, `mlruns/`, `*.pt/.pth/.ckpt/.onnx/.safetensors/.gguf`, `logs/`, `backups/`, `*.db/.sqlite`, `docker/**/data|logs|.env`, `database/data|backups/`, `*.sql.gz/.dump/.backup`.

No `git add -f` was used. The four files were staged with plain `git add -- <path>` (possible only because the rule no longer matches them): `git diff --cached --name-status` shows exactly four `A` entries and nothing else. **Nothing was committed.**

### Verification of the rules (`git check-ignore`)

| Expectation | Paths | Result |
|---|---|---|
| must NOT be ignored | the four files above | PASS (exit 1 each) |
| must stay ignored | `data/raw/x.csv`, `data/pipelines/real-orders.csv`, `data/pipelines/extra.json`, `data/quality/other.json`, `data/new.json`, `data/secret/anything.txt`, `web/nginx/html/data/private.json`, `ai/phase-21-demo/artifacts/*.joblib` and `evaluation.json`, `model.pkl`, `weights.pt`, `x.parquet`, `datasets/raw/x.csv`, `database/data/pg/base`, `.env`, `secrets/key.txt` | PASS (exit 0 each) |
| ignored-by-design local artifacts | `ai/phase-21-demo/artifacts/` is the only ignored non-cache directory left in the tree | PASS |

### Regression test added
`tests/phase_21/test_repo_integrity.py` extracts every repository-relative path literal from the test suite (55 paths), requires each to exist and not be git-ignored, names the four C1 files explicitly, and asserts that real/runtime data paths stay ignored. Verified to **fail** against the original `.gitignore` (reports all four files as ignored) and to pass now.

## 2. Clean-clone simulation

The real repository was only queried. Method (script kept in the session scratch directory):

1. `git ls-files -co --exclude-standard` lists what `git add -A` would commit under the new rules (481 files).
2. Exactly those files were copied to a scratch directory; `git init`, `git add -A` and a commit were run **there** (scratch repo, not the user's), and the committed set was compared: 481 = 481, identical.
3. The scratch repo was cloned; the clone was checked for the required files and for the absence of ignored local artifacts (`ai/phase-21-demo/artifacts/` absent), then the suite was run inside the clone.

| Check in the clone | Result |
|---|---|
| four C1 files present | PASS |
| `ai/phase-21-demo/artifacts/` absent (not committed; regenerated by `test_operational.py`) | PASS |
| `tests/final_validation.py` | **PASS** (failed before) |
| `tests/phase_21/test_frontend.py` | **PASS** (failed before) |
| `tests/phase_21/test_operational.py` | **PASS** (failed before) |
| `tests/phase_21/test_frontend_a11y.py`, `test_nginx_healthcheck.py`, `test_repo_integrity.py` | PASS |
| `tests/phase-04` (2), phase 05-10 (6 tests) | PASS |
| `network/tests` test + 6 validators | PASS (`VALID`) |

21 of 21 PASS. This is a **simulation of the intended commit**: a clone of the existing `278d1e3` still fails until the staged files and the other pending changes are committed.

## 3. H1 - Nginx healthcheck Host header

### Cause
`/healthz` is defined only in the `health.ad.serumayged.test` server block (`web/nginx/conf.d/health.conf`). The Compose healthcheck called `http://127.0.0.1:8080/healthz` without a Host header, so Nginx selected `default_server` and answered `return 444`; the container would have been reported `unhealthy`.

### Change (`docker/compose/web/docker-compose.yml`, healthcheck only)

```yaml
# before
test: ["CMD-SHELL", "wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1"]
# after
test: ["CMD", "wget", "-q", "-O", "/dev/null", "--header", "Host: health.ad.serumayged.test", "http://127.0.0.1:8080/healthz"]
```

Exec form avoids shell quoting; a non-zero `wget` exit still marks the check as failed, so the `|| exit 1` is not needed. Interval, timeout, retries and start period are unchanged.

Not changed (checked by the new test): `default_server` still `return 444` for every unknown Host (including `127.0.0.1` and `localhost`); `web.ad.serumayged.test`, `app.`/`api.` (503) and `health.` virtual hosts; the 405 rule for non-GET/HEAD; `127.0.0.1:8088:8080` publishing; image `nginx:1.27.5-alpine`; resource limits; read-only filesystem and capability drop.

### Static compatibility checks

| Check | Result |
|---|---|
| Compose parses; `docker compose config --quiet` (client only) for web, database, monitoring | PASS (exit 0 each) |
| Resolved healthcheck shows the 8 argv elements incl. `--header` / `Host: health.ad.serumayged.test` | PASS |
| `tests/phase_21/test_nginx_healthcheck.py`: the Host matches exactly one server block; that block listens on 8080, is not `default_server`, and defines `location = /healthz` returning 200; the default block keeps `return 444` with `server_name _`; neither `127.0.0.1` nor `localhost` is a named host; the image is the Alpine variant | PASS; verified to fail on the original Compose |
| `tests/phase-04/test_web_static.py` (Nginx/Compose assertions) | PASS |
| Image/command fit: `nginx:*-alpine` provides BusyBox `wget`; the command uses only `-q`, `-O` and `--header`, which BusyBox `wget` accepts | assessed from the documented BusyBox behaviour, **not executed** (no image present, pulling is forbidden) |

### Not run
The healthcheck was **not executed against a real Nginx or container**: no image was pulled, no container was created, Nginx was not started, `nginx -t` was not run, and the BusyBox `wget --header` support in the pinned image remains an expectation until the approved deployment step.

### Host requirement (documented)
The portal answers only for `web.ad.serumayged.test`; every other Host, including `127.0.0.1:8088`, is dropped with 444 **by design and must not be loosened**. This is now written in `web/nginx/README.md` ("Host header requirement"): use `curl -H "Host: web.ad.serumayged.test" http://127.0.0.1:8088/` or an approved name mapping (a hosts/DNS change needing its own approval).

## 4. Other checks run

| Check | Result |
|---|---|
| `git status` / `git diff --cached` / `git ls-files --error-unmatch` for the four files | four files staged, tracked-eligible; no other staged change |
| Python syntax (`py_compile` of the new tests and `final_validation.py`) | PASS |
| JavaScript syntax (`node --check site.js`) | PASS |
| YAML parse of the three Compose files (inside the clone's tests and `docker compose config`) | PASS |
| Secret scan, would-be commit set (481 files) | PASS: no hits, no sensitive file names |
| Secret scan, whole working tree incl. ignored | PASS: no hits; the only sensitive-named file is the ignored local model artifact `synthetic-classifier.joblib` (not committed) |
| Docker daemon, Nginx, PostgreSQL, ports, packages, WSL/Windows settings, Supabase/fitlog | not touched |

## 5. Files changed by this task

| File | Change |
|---|---|
| `.gitignore` | allow-list instead of `data/`; binary patterns |
| `docker/compose/web/docker-compose.yml` | healthcheck only |
| `web/nginx/README.md` | Host header requirement section |
| `tests/phase_21/test_nginx_healthcheck.py` (new) | H1 regression test |
| `tests/phase_21/test_repo_integrity.py` (new) | C1 regression test |
| `docs/testing/phase-21.5-remediation-validation.md` (new), `docs/project/final-audit-report.md`, `docs/project/deployment-readiness-matrix.md`, `docs/project/master-execution-tracker.md` | reports |
| index | four data files staged (plain `git add`, no `-f`) |

Pre-existing uncommitted work (frontend accessibility changes, the three audit reports, `phase-21-*` doc updates) was left as it was.

## 6. Remaining / out of scope

Left for later work, unchanged: **H2** (database `cap_drop: ALL`, no client path), **H3** (monitoring Compose gaps), **H4** (RAM 768 MiB, Docker engine stopped), A1-A10 inconsistencies (including the BKP01 address and the IP plan), stale README phase text, database/monitoring architecture, frontend design. The Phase 21.3 numbering overlap is still unresolved.

## 7. Completion criteria

| Criterion | State |
|---|---|
| C1 fixed | yes (rules narrowed, four files staged; effective once committed) |
| Required tests PASS in the clean-clone simulation | yes, 21/21 |
| H1 fixed | yes, statically; not run on real Nginx |
| Compose static validation PASS | yes |
| Working-tree changes preserved | yes |
| Changes reported | yes |
| No deployment | yes |

Pending for the user: review and commit (nothing was committed automatically). Phase 22 was not started.
