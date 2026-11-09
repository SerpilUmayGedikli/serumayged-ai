# Docker and Container Infrastructure

## Purpose

This document defines the non-deployed Docker baseline for SERUMAYGED AI. Docker Desktop is the sole Docker Engine; a second Engine must not be installed in WSL2.

## Architecture

Docker Desktop supplies the Linux Engine. The Docker CLI is the command-line client; a context selects that Engine. Windows inspection observed `desktop-linux`; the WSL CLI observed `default`, both with Engine access. Context must therefore be checked before every future deployment rather than assumed from a different shell. An image is an immutable application template; a container is its running instance. Docker Compose describes an isolated application project, but no SERUMAYGED Compose stack is deployed in Phase 02.

Volumes retain service data outside a container lifecycle; networks define communication boundaries. Future SGAI Compose projects use their own project name, networks and volumes, never an external project's resources. Healthchecks signal application readiness; they are not a substitute for monitoring. Logs are read with `docker logs` only after approval and must have retention limits in a future service design.

## Security and isolation

Use pinned image digests or reviewed version tags, minimal trusted images, non-root application users where supported, read-only filesystems where compatible, secrets outside Git, and no unreviewed host-port publication. Do not expose the Docker daemon TCP socket or port 2375. Containers are process-isolation units, not a complete security boundary.

## WSL2 implications

Docker Desktop runs a managed Linux environment integrated with WSL2. Its memory, CPU, disk, networking and lifecycle are governed by Docker Desktop and Windows. It is not a dedicated production Linux host; no Docker Desktop, WSL, firewall or Windows setting is modified by this phase.
