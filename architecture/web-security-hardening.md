# Web Security Hardening (Design Only)

Planned controls: `server_tokens off`; default Host rejection; GET/HEAD-only static route; 1 MiB request limit; short proxy timeouts; disabled directory listing by omission; hidden-file denial; access/error logging; security headers; approved rate/connection limits after real traffic baselining; and validated proxy headers. The CSP permits only same-origin static content. HSTS is intentionally absent until HTTPS is active and validated.

Rate limits must be sized from measured use, with trusted proxy boundaries defined first. Do not expose monitoring, MLflow, PostgreSQL or unprotected AI APIs publicly. These are configuration designs, not verified controls on a running endpoint.
