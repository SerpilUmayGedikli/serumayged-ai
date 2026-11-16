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

### Follow-up: tablet and wide-screen pass (2026-11-09)

Same temporary preview (127.0.0.1:8791), stopped afterwards. Chromium viewport emulation at 768×1024, 1440×900, 1540×900, 1920×1080, plus a 375×812 regression check.

| Check | Before | After fix |
|---|---|---|
| Horizontal overflow (768 / 1440 / 1540 / 1920 / 375) | none | none |
| Clipped badges, chips or headings at 768 px | none | none |
| Tablet: drawer menu used instead of fixed sidebar | PASS | PASS |
| Flow arrows (→) after a row wraps (architecture flow 768–1519 px, pipeline ≤1180 px) | arrow at the start of the new row, pointing from nothing | arrows hidden while wrapped; numbered steps 01–08 / 01–05 show order. Arrows only at ≥1540 px, where the 8-step flow fits one row (1440 px: 2 rows, no arrows; 1540 px: 1 row, arrows) |
| Resource labels at 768 px ("~460 of 16,074 MiB free") | wrapped to 2 lines in a fixed 92 px column | single line (`minmax(92px,max-content)`) |
| Server grid at 1920 px (content capped at 1430 px) | 5 columns → last row single card | 4 columns → 4/4/3 rows; 2 columns at 768 px, 1 at 375 px |
| Mobile flow | vertical ↓ arrows | unchanged, now numbered |
| Console errors | 0 | 0 |

After the CSS change: `test_frontend.py`, `test_web_ui.py`, `final_validation.py`, phase 07 and phase 10 tests PASS.

## Frontend quality, accessibility and integration audit (2026-11-09)

> Naming note: this is the user-numbered "Phase 21.3 frontend audit". It is unrelated to the existing step **21.3 Database Deployment** (`phase-21-database-deployment.md`), which remains `AWAITING_APPROVAL` and was not touched.

Scope: audit and fix of the existing portal only; no redesign. Temporary local previews (Python `http.server`-based, 127.0.0.1:8792/8793) were used and stopped afterwards; Nginx, Docker, ports other than these two temporary loopback ones, WSL/Windows/DNS settings and Supabase/fitlog were not touched.

### Accessibility findings and fixes

| # | Finding (before) | Fix |
|---|---|---|
| 1 | 10 `<section>` regions had no accessible name | `aria-labelledby` to their `<h2>` (status/resources section: `aria-label`) |
| 2 | Skip-link target `<main>` was not focusable | `tabindex="-1"` |
| 3 | Closed mobile drawer stayed in tab order and the accessibility tree | `visibility:hidden` while closed (delayed on close so the slide-out still animates) |
| 4 | Sidebar links had `outline:0`; focus looked identical to hover/active | 2 px cyan focus outline on `.side-nav` / `.side-footer` links |
| 5 | No focus management in the drawer | focus moves into the drawer on open, Tab/Shift+Tab wrap inside it, Escape or toggle restores focus to the button, drawer closes if the viewport grows past 900 px |
| 6 | `role="img"` on the "No telemetry collected" panel hid its explanatory text from screen readers | role removed |
| 7 | 8 progress/meter bars were unnamed divs duplicating adjacent text | `aria-hidden="true"` (values are in text beside each bar) |
| 8 | Search-result count lived in an element toggled with `hidden`, which is unreliable for live regions | always-present empty `role="status"` region, text debounced 300 ms; Escape in the search box clears it |
| 9 | Text contrast: tertiary text (`#5f7790`, `#6f859c`, `#70859d`, `#768ba2`, `#7088a1`) measured 3.9-4.3:1 in the worst-case gradient background (nav group labels, card captions, definition terms, footnotes, footer, timestamps, placeholder) | all five set to `#8399b0` (>= 5.09:1 worst case, 6.45:1 on page background) |
| 10 | Badge text 9 px | 9.6 px (`.6rem`); no clipping at any tested width |
| 11 | On mobile without JavaScript the navigation was unreachable | `<noscript>` "Menu" link to the drawer (`:target`), and the toggle button is shown only when JS adds `.js` |
| 12 | Search placeholder truncated at 768 px; shortcut and separators not conveyed | shorter placeholder, `aria-keyshortcuts="/"`, decorative breadcrumb `/` hidden from AT, `color-scheme: dark` meta/CSS |

Checked and already correct: one `<h1>`, 48 headings with no skipped level; all inputs labelled (visually hidden text); all buttons typed and named; no duplicate ids; every `aria-controls`/`aria-labelledby` target exists; `aria-expanded` and `aria-pressed` state kept in sync; `aria-current="location"` follows scrolling; `lang="en"`, title, viewport allows zoom; `prefers-reduced-motion` disables transitions/animations/smooth scroll; interactive targets >= 24x24 px at every width; no horizontal scroll.

Contrast method: computed in the browser for every visible text node against all background candidates of its ancestor chain (including every gradient stop), AA 4.5:1 (3:1 large text). Before: 6 text-colour groups failed. After: 0. The one other hit (hero "Beyond Boundaries." in gradient-clipped transparent text) is a false positive: large text, cyan-to-blue gradient on the dark page background.

### Responsive checks (Chromium pane, viewport emulation)

| Width | Horizontal scroll | Clipped text | Targets < 24 px | Layout |
|---|---|---|---|---|
| 375 | none | none | none | drawer menu, 1-column grids, vertical flow with down arrows |
| 768 | none | none | none | drawer menu, 2 columns, wrapped flow without arrows |
| 1440 | none | none | none | fixed sidebar, 3 server columns, flow wraps (no arrows) |
| 1540 | none | none | none | flow on one row with arrows |
| 1920 | none | none | none | content capped at 1430 px, 4 server columns |

### Other browsers

| Browser | Result |
|---|---|
| Firefox 137.0 (installed, headless screenshots at 375, 768, 1440, 1540, 1920; temporary profile) | Layout, gradient text, grids, search field and sidebar render correctly; all five captures reviewed. JavaScript behaviour in Firefox was **not** exercised (screenshot mode only). |
| Safari | `NOT_RUN` - not available on this Windows host; nothing installed. |
| Edge / Chrome (installed) | Not separately tested; same engine as the Chromium pane used above. |

### Security and CSP compatibility

| Check | Result |
|---|---|
| External CDN / URL / `@import` / `url()` in HTML, CSS, JS | none (static test + browser resource list: only same origin) |
| Inline JavaScript, inline event handlers | none |
| Inline `style=""` attributes | none (meter widths are classes; inline styles would be blocked by the CSP) |
| `fetch`, `XMLHttpRequest`, `WebSocket`, `eval`, `Math.random`, `setInterval` | none (`setTimeout` is used only for the status debounce and focus retry) |
| Secrets / sensitive data | repo-wide pattern scan (cloud keys, tokens, private keys, quoted passwords) found nothing; no `.env`, key, certificate, database or model files tracked (only `*.env.example` placeholders); no Supabase/fitlog reference under `web/`; `.claude/launch.json` is a loopback preview definition only |
| CSP policy vs. design | `default-src 'self'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'` is compatible: portal uses one same-origin stylesheet and one same-origin script. **Simulation**: a temporary Python server replayed the four headers parsed from `web/nginx/snippets/security-headers.conf`; with them present the page rendered, search/filters/menu worked, 0 `securitypolicyviolation` events, 0 console messages. |
| Header delivery in Nginx | Static review only. `nginx.conf` includes `snippets/*.conf` at `http` level and no `server`/`location` block defines its own `add_header`, so the headers should be inherited everywhere. **Not verified** - `nginx -t` and real responses are `NOT_RUN` (no Nginx installed or started). The CSP above must not be reported as applied until checked on a real Nginx response. |

Deployment note for the later web step (not changed here): `default.conf` returns 444 for any Host other than the configured names, so a request to `http://127.0.0.1:8088/` without `Host: web.ad.serumayged.test` will be dropped. Reaching the portal will need that Host header (or a name mapping, which is a Windows/DNS change outside this task). Optional hardening to consider then: `Permissions-Policy`, `Cross-Origin-Opener-Policy`.

### Tests run (final state)

| Check | Result |
|---|---|
| `node --check site.js` | PASS |
| CSS: balanced braces, every `var(--x)` defined, no external `url()`/`@import` | PASS |
| `py_compile` (automation/python, ai/ml/evaluate.py, development/common.py, new tests) and `bash -n automation/bash/*.sh` (the CI steps) | PASS |
| `tests/phase_21/test_frontend_a11y.py` (new: headings, landmarks, names, labels, ARIA refs, focus CSS, drawer CSS, reduced motion, 13 text colours >= 4.5:1; verified to fail on the pre-audit files) | PASS |
| `tests/phase_21/test_frontend.py` | PASS |
| `tests/phase_21/test_operational.py` | PASS |
| `tests/phase-04/test_web_ui.py`, `test_web_static.py` | PASS |
| `tests/phase_05`, `06`, `07`, `08`, `09`, `10` | PASS |
| `tests/final_validation.py` (the CI integration test) | PASS |

12 test files, all PASS.

Browser interaction checks on the final files (under the replayed CSP): search "backup" gives "2 of 26 catalogue cards shown"; status chip; sidebar link to `#phases` sets `aria-current`; drawer focus-in 8/8 openings, Tab and Shift+Tab wrap, Escape/toggle restore focus, link click closes. Note: the first attempts were flaky because the embedded pane throttles an unfronted tab (frames and `focus()` stall); after fronting the tab the result was 8/8 and the page code needed no change.

## NOT_RUN

- Nginx `nginx -t`, container serving and real response headers (so the real CSP is unverified); Docker, database, monitoring, backup and any deployment tests (out of scope).
- Safari; Firefox JavaScript behaviour; real touch devices.
- Real screen readers (NVDA, JAWS, VoiceOver) and native Tab traversal: the pane's key tool does not drive native focus movement, so keyboard behaviour was verified with scripted focus and synthetic `KeyboardEvent`s.
- axe / Lighthouse (nothing installed); forced-colors / Windows High Contrast mode.

## Known gaps

- Portal content is hand-maintained HTML; it does not read `data/phase-21-status.json`, so docs and page must be updated together.
- Scroll-spy can briefly highlight the previous section during smooth scrolling.
- Resource snapshot is from the Phase 21.0 audit and will age; it is labelled as recorded.
- Captions and badges are small (about 9.6-11 px) although contrast passes; dark theme only (no light colour scheme).
