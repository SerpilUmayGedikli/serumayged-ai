# Faz 12 — Kubernetes Networking

Cluster içi Service CIDR ve Pod CIDR, Faz 03 özel IP tasarımıyla çakışmamalıdır. Ingress yalnızca onaylı reverse proxy üzerinden tasarlanır. Varsayılan deny NetworkPolicy, namespace-arası açık izin ve egress allow-list önerilir. CNI, DNS, LoadBalancer, Ingress controller veya port açma uygulanmamıştır.
