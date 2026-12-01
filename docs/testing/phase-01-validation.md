# Phase 01 Validation — SGAI-LNX01

## Scope and safety outcome

Phase 01 created repository-local scripts, documentation and isolated tests only. No package was installed; no real user/group, hostname, DNS, firewall, SSH daemon configuration, systemd setting or public port was changed. No secret material was added.

## Environment observed (read-only)

| Item | Observation |
| --- | --- |
| Repository / branch | Current workspace; `master`; Phase 00 files were uncommitted before this phase |
| WSL distribution | Ubuntu 24.04.3 LTS, WSL version 2 |
| User / privilege | regular WSL user (UID 1000; name masked under REL-04 on 2026-12-01); member of `sudo`, but no privileged command was executed |
| systemd | Present and PID 1; `systemctl is-system-running` returned `running` |
| OpenSSH | Client installed (OpenSSH 9.6p1); `sshd` server binary absent |
| Root disk / memory at inspection | 1007G filesystem, 1% used; 7.6 GiB visible WSL memory, 4.1 GiB available |

Visible WSL memory is dynamically allocated and does not replace the architecture's 16 GB Windows-host capacity constraint.

## Files created or modified

- Created `linux/SGAI-LNX01/` with inventory, users, services, SSH, logging, reusable scripts, tests and Turkish documentation.
- Created `docs/testing/phase-01-validation.md`.
- Modified root `README.md` only to link the current phase.
- Runtime-created `linux/SGAI-LNX01/lab-filesystem/` is an intentional isolated exercise directory; it contains no secrets.

## Tests executed

| Test | Result | Notes |
| --- | --- | --- |
| Bash syntax (`bash -n`) for all phase scripts | Pass | No external linter installed or installed by this phase |
| `test-inventory.sh` | Pass | Human output, JSON validity, resource/network reports |
| `test-user-management.sh` | Pass | Username validation and dry-run proposals; no account changed |
| `test-permissions.sh` | Pass with WSL limitation | Isolation verified; POSIX mode assertions skipped on `v9fs` |
| `test-health-check.sh` | Pass | JSON/status, service detection, and absent-`sshd` audit behavior |

## WSL2 limitations and resource impact

The repository is on a Windows-mounted `v9fs` path. It may display `777` and not persist chmod/setgid/sticky bits; the exercise commands remain documented, but authoritative permission testing belongs on a Linux ext4 path or dedicated VM. WSL2 networking, lifecycle, host firewall and resource allocation differ from a dedicated Ubuntu Server. The tools run on demand and create no daemon, container, listening port or persistent service.

## Security review

Implemented safeguards: read-only audits; explicit command availability checks; quoted Bash variables; dry-run user/group proposals; explicit confirmation gate for the optional user creation path; no hardcoded credentials; lab-directory boundary check; and ignored secret/artifact patterns. Recommendations such as package patching, key-only SSH, firewall rules, backups, central logging and server hardening are documented only and require separate approval.

## Remaining manual exercises

1. Run the permission lab from an ext4-backed WSL path if genuine POSIX mode verification is required.
2. Review the generated dry-run user/group commands before any approved account creation.
3. If a dedicated Ubuntu Server is later introduced, validate `sshd_config.example` with `sshd -t`, arrange console recovery, then apply it through change control.
4. Decide WSL/Docker installation ownership before deploying any container in a later phase.
