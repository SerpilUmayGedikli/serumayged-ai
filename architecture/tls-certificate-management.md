# TLS and Certificate Management

HTTPS is HTTP protected by TLS. During TLS handshake a server presents a certificate chain; the client validates it to a trusted Certificate Authority, then negotiated keys protect traffic. The public key can be distributed; the private key must never enter Git or logs. Self-signed certificates are suitable only for explicitly trusted lab testing; enterprise internal services may use an approved internal CA.

Future TLS termination belongs at SGAI-WEB01 after DNS, firewall and certificate ownership are approved. Prefer TLS 1.2/1.3; TLS 1.0/1.1 are excluded. Track issuer, subject/SAN, expiry, owner and renewal date; validate renewal before expiry and retain rollback material outside Git. No certificate, key or TLS listener is created in Phase 04.
