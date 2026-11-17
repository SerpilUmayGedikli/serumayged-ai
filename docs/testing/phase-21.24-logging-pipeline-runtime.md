# Faz 21.24 - SGAI-MON01 log pipeline: runtime verification (Section B)

**Date:** 2026-11-18 (host time +03:00) · **Result:** `PIPELINE_PARTIAL`
Alloy shipped its own logs to Loki, and Grafana served and provisioned the Loki datasource. Authenticated Grafana datasource checks were **not run** (section 5). Nothing is `DEPLOYED`; the three containers were stopped and removed at the end of the phase.

> Limits: the Docker engine was already running (started by the user, not by this phase). WSL was not started. Images pulled: `grafana/grafana:11.5.2` and `grafana/alloy:v1.22.0`; `grafana/loki:3.4.2` was already present from Phase 21.23. Only `loki`, `alloy` and `grafana` were created. No `-v`, no volume deletion, no prune. The only host port is `127.0.0.1:3000`.

## 1. Start checks (B0)

| Check | Result |
|---|---|
| Git | HEAD `e95f13a` (Section A) on top of `3869abb`, 21 commits, clean before Section B |
| Host available RAM (4 samples, about 30 s, 00:35) | 2,473 / 2,529 / 2,600 / 2,839 MiB; minimum 2,473 MiB, above the 2 GiB gate |
| Docker | server 28.3.2, 8.2 GB VM memory, 20 CPUs |
| Project-external containers | 11 `supabase_*_fitlog` and `focused_jones`, all `exited`, same states before and after Section B |
| Port 3000 on host | no listener before start |
| `sgai_loki_data`, `sgai_mon_net` | present from Phase 21.23 and used as they were |

## 2. Start (B1)

- `docker pull grafana/grafana:11.5.2` and `grafana/alloy:v1.22.0` completed (Alloy 957 MB, Grafana 744 MB).
- `up -d loki alloy grafana` (profile `logging`) created `sgai_alloy_data`, `sgai_grafana_data` and `sgai_mon_edge`. **All three were created in this phase.**
- Loki was `healthy` after **24 s** (`start_period` 240 s, probe interval 15 s). In Phase 21.23 the first `/ready` 200 took about 3 minutes. The difference is **not explained** (`UNKNOWN`); this is one measurement.
- `GRAFANA_ADMIN_PASSWORD` was generated in the shell for this start. It was never printed, written to a file or recorded.

## 3. Network isolation (B2)

| Target | Result |
|---|---|
| `127.0.0.1:3100/ready` (Loki) | no answer |
| `127.0.0.1:12345` (Alloy UI) | no answer |
| `127.0.0.1:9095` (Loki gRPC) | no answer |
| `127.0.0.1:3000/api/health` (Grafana) | `200`, `database: ok`, version 11.5.2 |

`docker inspect`: Loki `ports={}`, network `sgai_mon_net`; Alloy `ports={}`, network `sgai_mon_net`, user `473:473`; Grafana `3000/tcp` bound to `127.0.0.1:3000`, networks `sgai_mon_edge` and `sgai_mon_net`, user `472`. **VERIFIED.**

## 4. Alloy to Loki (B3)

Query inside the Loki container (`{job="sgai_alloy"}`, last hour): 1 stream, 3 lines, labels `job="sgai_alloy"`, `host="SGAI-MON01"`, `component="alloy"`, `service_name="alloy"`, `detected_level="info"`. Label names returned by `/labels`: `component`, `host`, `job`, `service_name`. Alloy log: 0 error or warn lines. **VERIFIED.**

Grafana's log shows `inserting datasource from configuration name=Loki uid=sgai-loki` and `name=Prometheus uid=sgai-prometheus`. **VERIFIED** that provisioning loaded both files.

## 5. Grafana to Loki from the host (B4): VERIFIED (second attempt, with owner permission)

- Host `GET /api/health`: `200` (**VERIFIED**; public endpoint).
- A first authenticated attempt was denied by the auto-mode permission classifier. The owner then granted permission in chat, and the check was run on the second attempt.
- **Lab admin password reset (state change):** the Grafana container had been removed in B8, so its admin password could no longer be read. The password was already stored in `sgai_grafana_data` from the first start, so a new `GRAFANA_ADMIN_PASSWORD` would not have applied. `grafana cli admin reset-admin-password` was run once in a one-off `grafana` container on this local test instance, using a value generated in the shell. The value was never printed, written to a file or recorded.
- Authenticated results, using the admin credential from the container environment, with the credential kept out of output and files:
  - `GET /api/datasources/uid/sgai-loki`: `200`; name `Loki`, type `loki`, URL `http://loki:3100`, not default, access `proxy`.
  - `GET /api/datasources/uid/sgai-loki/health`: `200`, `{"status":"OK","message":"Data source successfully connected."}`.
  - Proxy `labels` (`/api/datasources/proxy/uid/sgai-loki/loki/api/v1/labels`): `200`, labels `component`, `host`, `job`, `service_name`.
  - Proxy `query_range` for `{job="sgai_alloy"}` (last 2 h): `200`, 1 stream, 5 lines, labels `host="SGAI-MON01"`, `job="sgai_alloy"`.
  - Anonymous `GET /api/datasources`: `401`.
- An earlier proxy call returned `400` only because of a bad `start=0` parameter in my request (outside the Loki limit); with the parameter removed it returned `200`.
- The three containers were stopped and removed again afterwards (no `-v`); all three volumes were kept.

## 6. Persistence (B6)

`stop grafana alloy loki`, then `start loki`; Loki was `healthy` after about 33 s; then `start alloy grafana`. A query afterwards returned 8 lines: the 3 earlier lines plus Alloy self-logs written after the restart. Grafana `/api/health` returned `200`. RestartCount was 0 for all three. **VERIFIED** for Loki and Alloy data. Grafana data persistence is **INDIRECT** (volume `sgai_grafana_data` created; stored settings not checked, because that needs the authenticated check in section 5).

## 7. Memory (B7)

| Service | Memory at B7 | Limit | Share |
|---|---|---|---|
| Loki | 64.38 MiB | 512 MiB | 12.6 % |
| Alloy | 40.84 MiB | 256 MiB | 16.0 % |
| Grafana | 73.75 MiB | 384 MiB | 19.2 % |

Host RAM stayed between 2.4 and 2.8 GiB during the samples taken; the 1 GiB stop rule was not reached.

## 8. Warnings from the saved logs

- **Loki:** 4 × `context canceled` (scheduler, at shutdown), 2 × `empty ring` (at startup), 1 × `failed to run compaction` and 1 × `failed to apply retention`, both `context canceled` at shutdown. The retention pass was **interrupted by the stop**; this is not evidence of a retention failure, and the 24 h deletion is still not verified (section 9).
- **Alloy:** none.
- **Grafana:** migration and startup warnings (`Skipping migration: Already executed`, `duplicate metrics collector registration`, missing bundled plugins directory). No runtime errors.

## 9. 24-hour deletion (B5): NOT_OBSERVED (too early)

The Phase 21.23 smoke lines date from 17.11.2026 at about 19:40 (+03:00). With a 24 h retention and a 2 h delete delay, deletion is not expected before about 18.11.2026 21:40 (+03:00); this run was at about 00:40 on 18.11. The smoke data was not checked after that time, and no retention setting was changed.

## 10. Cleanup (B8)

- `stop grafana alloy loki`, then `rm -f grafana alloy loki`. No `-v`, no `down -v`, no prune.
- Project containers: none left. Project-external containers identical to the B0 list.
- Volumes **kept**: `sgai_loki_data` (since 17.11.2026 16:34), `sgai_alloy_data` (created 18.11.2026 00:39), `sgai_grafana_data` (created 18.11.2026 00:39).
- Networks **kept**: `sgai_mon_net` (internal) and `sgai_mon_edge` (created in this phase, not internal).
- Images kept: `grafana/grafana:11.5.2`, `grafana/alloy:v1.22.0`, `grafana/loki:3.4.2`.
- Nothing with a credential was written to the repository or to any file.

## 11. Requirement state (Section B)

| Item | State |
|---|---|
| B1 start, Loki healthy | VERIFIED (24 s) |
| B2 isolation; Grafana on loopback only | VERIFIED |
| B3 Alloy to Loki with the required labels | VERIFIED |
| B4 host to Grafana to Loki | VERIFIED (authenticated checks, second attempt) |
| B5 24 h deletion | NOT_OBSERVED (too early) |
| B6 persistence (Loki and Alloy) | VERIFIED; Grafana INDIRECT |
| B8 cleanup | VERIFIED |

Result `PIPELINE_PARTIAL`: Section A is committed, B2, B3 and B4 pass, B5 is not yet possible, and Grafana's own persistence (B6) is still INDIRECT.
