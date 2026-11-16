# Phase 21.2 — Frontend Implementation (Operations Portal)

**Status:** STATICALLY_VALIDATED + local browser preview verified · **Not deployed**
**Date:** 2026-11-09
**Scope:** frontend files only. No Docker, container, network, volume, port publishing, Nginx installation/start, Windows/WSL/firewall/DNS change or Supabase/fitlog contact.

## Starting point

The previous session stopped mid-rewrite. The three files were syntactically valid but incomplete:

- Sections required by existing tests had been renamed (`overview`, `ai-research`, `systems`, `lab-status`, `portal`, `portal-search`, `aria-controls="nav-links"`), so `tests/phase-04/test_web_ui.py`, `tests/final_validation.py`, `tests/phase_07_monitoring` and `tests/phase_10_security` failed.
- `.sr-only` was referenced but not defined (screen-reader labels rendered visibly).
- Resource meters used inline `style="width:…"`, which the shipped CSP (`default-src 'self'`) blocks; CPU/disk bars showed percentages not backed by evidence.
- No 11-server catalogue, monitoring section, AI/ML experiment section, phase progress or status filters.
- Some labels contradicted documentation (Automation `CONFIGURED`, Linux `DESIGNED`).

At that time the repository had no commits (the first commit `278d1e3` came later), so `git diff` was unavailable; the review was done against the current file content and existing tests/documentation.

## Changed files

| File | Change |
|---|---|
| `web/nginx/html/index.html` | Completed portal structure (kept sidebar/topbar/hero/catalogue/architecture/status/operations/docs). |
| `web/nginx/html/assets/site.css` | Kept existing design tokens; added components, `.sr-only`, width classes (CSP-safe), 1180/900/760/620 px breakpoints. |
| `web/nginx/html/assets/site.js` | Rewritten: menu, scroll-spy, search + filters, keyboard support. No network calls. |
| `tests/phase_21/test_frontend.py` | New offline test. |
| `tests/phase_07_monitoring/test_monitoring.py`, `tests/phase_10_security/test_security.py` | `read_text(encoding='utf-8')` added; they failed on Windows cp1252 decoding of the UTF-8 portal. |
| `.claude/launch.json` | Local preview definition only (`python -m http.server 8791 --bind 127.0.0.1`). |

## Interface features

| Feature | Section id | Data source |
|---|---|---|
| Responsive sidebar, grouped nav, mobile drawer with backdrop | `#nav-links` | — |
| Top navigation, breadcrumb, global search (`/` shortcut) | `.topbar`, `#portal-search` | — |
| Corporate hero | `#overview` | — |
| Summary cards (11 servers, 22 phases, 15 domains, 2 awaiting approval, 0 deployed, 1 healthy local test) | `.summary-grid` | project-status, deployment inventory |
| 11 logical server catalogue with zone, planned profile, runtime state and status filter | `#systems` | `architecture/server-inventory.md`, `docs/project/project-status.md`, Phase 21 inventory |
| Filterable service/domain catalogue | `#portal` / `#infrastructure` | existing cards, labels corrected |
| Request flow + network zones (fictional `10.30.0.0/16`) | `#architecture` | network/identity/backup architecture docs |
| Monitoring & Observability: planned pipeline (all NOT_RUN), empty-state instead of charts, memory gate 896 vs ~460 MiB | `#monitoring` | `phase-21-monitoring-deployment.md` |
| AI/ML experiment: recorded Phase 21.7 metrics, lifecycle steps, GPU NOT_DEFINED | `#ai-research` | `phase-21-ai-ml-implementation.md` |
| Operational status + recorded capacity snapshot | `#lab-status` | `phase-21-predeployment-audit.md` |
| Phases 00–21 + Phase 21 steps | `#phases` | `project-status.md`, `phase-21-execution-tracker.md` |
| Operations guardrails, documentation paths | `#operations`, `#documentation` | — |

## Honesty rules applied

- No `RUNNING`/`ONLINE`/`DEPLOYED` claim. Only `sgai-ml-demo` (SGAI-AI01) is `HEALTHY`, always labelled "local test".
- Statuses used: `HEALTHY`, `AWAITING_APPROVAL`, `BLOCKED_RESOURCE_LIMIT`, `NOT_RUN`, `LAB_VALIDATED`, `STATICALLY_VALIDATED`, `DESIGNED`, `PLANNED`, `NOT_DEFINED`.
- Resource values are the single recorded audit snapshot, labelled `RECORDED SNAPSHOT`. Only RAM has a bar (computed from 460 of 16,074 MiB). CPU utilisation and GPU are `NOT_RUN`; disk shows free space only (total not recorded).
- AI metrics are labelled "recorded offline test result, not a live model metric".
- No charts, canvas, random data, intervals or fetch calls. Monitoring shows an explicit "No telemetry collected" empty state.
- No external CDN, font or URL; all assets same-origin and compatible with the existing CSP (no inline style/script/handlers).

## Interactions

Sidebar links → section anchors (with sticky-header offset); active link + breadcrumb follow scroll; mobile menu toggles via button, closes on backdrop, `Escape` or link click and updates `aria-expanded`; search filters both catalogues by text (multi-word AND) with live result count and empty states; per-catalogue status chips (`aria-pressed`); `Enter` in search scrolls to the first match.

## Phase 21.3 frontend audit changes (2026-11-09)

User-numbered quality audit; unrelated to the 21.3 Database Deployment step (still `AWAITING_APPROVAL`). No redesign; details and evidence in `docs/testing/phase-21-frontend-validation.md`.

| File | Change |
|---|---|
| `web/nginx/html/index.html` | Named landmarks (`aria-labelledby`/`aria-label`), focusable `<main>`, `<noscript>` menu link, `aria-hidden` meters, no `role="img"` on the empty-telemetry panel, always-present status live region, shorter search placeholder, `aria-keyshortcuts`, `color-scheme`/`theme-color` meta |
| `web/nginx/html/assets/site.css` | Contrast: five tertiary text colours changed to `#8399b0`; focus outline for sidebar links; closed mobile drawer `visibility:hidden`; `:target`/noscript fallback; `.js`-gated menu button; empty status region visually hidden; badge text 9.6 px; flow arrows only when the flow fits one row |
| `web/nginx/html/assets/site.js` | Drawer focus management (focus in, Tab wrap, Escape/toggle restore, auto-close above 900 px), debounced status announcements, Escape clears search, `.js` class |
| `tests/phase_21/test_frontend_a11y.py` | New static accessibility and contrast test |

Honesty rules unchanged: no status, value or chart was added or altered; visible text is identical except the search placeholder.

## Not done / next

Deployment (web runtime, AWAITING_APPROVAL; the real Nginx CSP delivery stays unverified until then) and later — not started. See `docs/testing/phase-21-frontend-validation.md` for test evidence and known gaps.
