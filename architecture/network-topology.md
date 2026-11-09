# Network Topology

`ad.serumayged.test` is internal-only. Use non-routable, isolated lab segments chosen at implementation time to avoid collisions with the home network. No port-forwarding or public DNS is part of the baseline.

```text
Windows 11 host
  ├─ WSL2 Ubuntu / Docker private networks
  │    ├─ SGAI-WEB01 ── SGAI-DB01
  │    ├─ SGAI-MON01 (scrapes approved targets)
  │    └─ SGAI-AI01 / SGAI-MLO01
  └─ Later isolated virtual network
       ├─ SGAI-NET01 (OPNsense)
       ├─ SGAI-DC01 (ad.serumayged.test)
       └─ client test VMs

Optional: SGAI-CLD01 ← WireGuard/SSH with keys only, after offer verification
```

Network controls: default-deny inbound filtering, separate data and management paths where feasible, SSH keys instead of passwords, least-privilege service accounts, secret values outside Git, and log collection with bounded retention. The optional cloud node is never a dependency for local operation.
