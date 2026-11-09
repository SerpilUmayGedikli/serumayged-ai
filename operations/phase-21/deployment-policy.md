# Phase 21 Deployment Policy

Only `sgai-*` resources defined in `service-registry.json` may be considered. Before each deployment, record resource snapshot, Docker/port inventory, owner and rollback target. Image pulls, containers, networks, volumes and host ports require explicit approval. Never touch `*fitlog*` or Supabase resources. A failed readiness check blocks deployment; it must not be bypassed.
