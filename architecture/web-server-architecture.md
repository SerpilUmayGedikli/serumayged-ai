# SGAI-WEB01 Web Server Architecture

SGAI-WEB01 is a logical Nginx placement in the planned DMZ (`10.30.60.10`), not a running server. Logical flow: Authorized client → future firewall → SGAI-WEB01/Nginx → approved internal application service. Nginx serves static content, selects server blocks, terminates TLS only after approved certificates exist, proxies dynamic requests only to approved upstreams, and writes access/error logs.

Nginx must not connect directly to SGAI-DB01. The database stays in Database Network and is accessed only by approved application/AI services. HTTP/HTTPS policy, headers, health endpoint, logs and future upstream timeouts are defined in repository files; no public endpoint, DNS record or firewall rule exists.
