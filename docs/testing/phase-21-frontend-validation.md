# Phase 21.2 — Frontend Validation

**Date:** 2026-11-09 · **Environment:** Windows 11, Python 3.12, Node v22.13.0, Claude desktop built-in browser
**Result:** PASS (static + local browser preview). Nginx/Docker runtime: NOT_RUN.

## Automated tests

| Test | Result |
|---|---|
| `node --check web/nginx/html/assets/site.js` | PASS |
| `tests/phase_21/test_frontend.py` (new) — HTML tag balance, unique ids, every `#anchor` resolves, local assets exist, no inline style/script/handler, no external URL/fetch, 11 server cards, phases 00–21, no RUNNING/ONLINE/DEPLOYED claim, allowed status set, no canvas/random/timers, breakpoints, CSS brace balance | PASS |
| `tests/phase-04/test_web_ui.py` | PASS (was FAIL before this session) |
| `tests/final_validation.py` | PASS (was FAIL before this session) |
| `tests/phase_07_monitoring/test_monitoring.py` | PASS (was FAIL: missing heading + cp1252 decode) |
| `tests/phase_10_security/test_security.py` | PASS (was FAIL: missing heading + cp1252 decode) |
| `tests/phase-04/test_web_static.py` | PASS |
| `tests/phase_05`, `06`, `08`, `09` | PASS |
| `tests/phase_21/test_operational.py` | PASS |

## Browser preview (temporary, local)

`python -m http.server 8791 --bind 127.0.0.1 --directory web/nginx/html` started through the desktop preview (8765 was in use and was left alone); stopped after testing.

| Check | Result |
|---|---|
| Page loads, CSS/JS applied, console errors | PASS, 0 errors |
| Search "approval" | 5 of 26 cards shown, status message correct |
| Server filter "Planned" | NET01, CLD01, K8S01 only; `aria-pressed` updated |
| No-match search | both empty states shown; cleared afterwards |
| Sidebar link → section, breadcrumb text | PASS (after fixing icon glyph in breadcrumb) |
| Horizontal overflow at ~1009 px | found 6 px (AI grid), fixed → none |
| Mobile 375×812: drawer open/backdrop/`aria-expanded`, Escape close, link close | PASS |
| Mobile horizontal overflow | none |
| Mobile search width | was 50 px, fixed → full-width row |

Visual review was done from screenshots in the built-in browser at ~1024 px and 375 px.

## NOT_RUN

- Nginx `nginx -t`, container serving, real HTTP headers: the CSP is not sent by `http.server`, so CSP enforcement in a browser was not observed (static test confirms no inline style/script).
- Tablet (768 px) and very wide (>1430 px) screenshots; Firefox/Safari; real touch devices.
- Automated accessibility audit (axe/Lighthouse) and contrast measurement.
- Docker, monitoring, backup and any deployment tests (out of scope).

## Known gaps

- Portal content is hand-maintained HTML; it does not read `data/phase-21-status.json`, so docs and page must be updated together.
- Scroll-spy can briefly highlight the previous section during smooth scrolling.
- Resource snapshot is from the Phase 21.0 audit and will age; it is labelled as recorded.
