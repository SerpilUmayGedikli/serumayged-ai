# SGAI-WEB01 Nginx Configuration

This is a static, un-deployed Nginx design. It uses one small worker and 256 connections for the constrained lab. `web` serves static content; `app` and `api` intentionally return 503 until approved, real internal backends exist. The default server returns 444 for unknown Host headers. `health.ad.serumayged.test` is future-only.

TLS parameters are placeholders; no certificate/private key is present. Do not run Nginx, bind a port, add DNS, or apply this configuration in Phase 04.

## Host header requirement (intentional)

Virtual hosts are selected by the `Host` header. The portal answers only for `web.ad.serumayged.test`; `app.`/`api.ad.serumayged.test` return 503; `health.ad.serumayged.test` serves `/healthz`; every other Host (including `127.0.0.1:8088` and `localhost:8088`) reaches `default_server` and is dropped with `return 444`. This is deliberate and must not be loosened. Consequences once the service is approved and running:

- Reach the portal with the name, for example `curl -H "Host: web.ad.serumayged.test" http://127.0.0.1:8088/`, or via a name mapping for `web.ad.serumayged.test` (a hosts/DNS change that needs its own approval).
- The container healthcheck in `docker/compose/web/docker-compose.yml` sends `Host: health.ad.serumayged.test` to `http://127.0.0.1:8080/healthz` for exactly this reason. The check has been reviewed statically only; it has not been run against a real Nginx (Phase 21.5 remediation, `docs/testing/phase-21.5-remediation-validation.md`).

The landing page assets live beneath `html/assets/` and use absolute `/assets/site.css` and `/assets/site.js` paths. The existing Compose mount maps the entire `html/` directory to Nginx's `/usr/share/nginx/html`, so no Nginx or Compose change is required to serve them. No CDN, framework, remote font or runtime backend is used.
