# Architecture Overview

SERUMAYGED AI combines enterprise infrastructure engineering and AI/MLOps practice on one constrained local workstation. The host is the control plane; WSL2 Ubuntu is the primary Linux lab; containers provide lightweight, disposable services. Later, a separate supported machine may host Proxmox. Optional free cloud is a non-critical, independently verified extension.

## Zones and trust boundaries

| Zone | Location | Intended contents | Boundary |
| --- | --- | --- | --- |
| Host management | Windows 11 | Git, editor, WSL/Docker control | Host firewall, least privilege |
| Lab services | WSL2 / Docker | Nginx, PostgreSQL, monitoring, Qdrant, MLflow | Loopback/private Docker networks |
| Identity/network lab | Later VM or isolated virtual network | Samba AD/OpenLDAP, FreeRADIUS, OPNsense | No bridge to home LAN by default |
| AI compute | WSL2, sequential workload | Python environments, local inference | 4 GB VRAM and RAM limits |
| Optional edge | SGAI-CLD01 | SSH/VPN/deployment practice | Only if a checked free offer exists |

## Design constraints

Only one high-resource profile runs at a time. Containers are preferred to VMs; VMs are justified only for OS/network isolation. Docker is selected only after inspecting whether Docker Desktop already manages the WSL distribution; a second Docker Engine must not be installed into that same distribution.

See [hybrid-deployment-model.md](hybrid-deployment-model.md), [network-topology.md](network-topology.md), and [ai-infrastructure.md](ai-infrastructure.md).
