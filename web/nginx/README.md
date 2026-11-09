# SGAI-WEB01 Nginx Configuration

This is a static, un-deployed Nginx design. It uses one small worker and 256 connections for the constrained lab. `web` serves static content; `app` and `api` intentionally return 503 until approved, real internal backends exist. The default server returns 444 for unknown Host headers. `health.ad.serumayged.test` is future-only.

TLS parameters are placeholders; no certificate/private key is present. Do not run Nginx, bind a port, add DNS, or apply this configuration in Phase 04.

The landing page assets live beneath `html/assets/` and use absolute `/assets/site.css` and `/assets/site.js` paths. The existing Compose mount maps the entire `html/` directory to Nginx's `/usr/share/nginx/html`, so no Nginx or Compose change is required to serve them. No CDN, framework, remote font or runtime backend is used.
