# Architecture Decision Records - index and numbering standard

Last reviewed: Phase 21.10. This directory holds every architecture decision record (ADR) of the project. Status labels are used literally and only with the evidence described below.

## Numbering standard

`ADR-<scope>-<nnn>` where `<scope>` is the phase that raised the decision (`P21` = Phase 21) and `<nnn>` is a three-digit sequential number inside that scope. Numbers are never reused or renumbered; a replaced decision keeps its id and gets the status `SUPERSEDED` with a pointer to its successor. Always cite the full id (for example `ADR-P21-001`), never a bare number.

**Legacy records.** `ADR-006` (zero-budget deployment) and `ADR-007` (hybrid AI compute) predate this standard. They use a plain global sequence without a scope (numbers 001-005 were never written). They are accepted, are cited by their existing ids and are **not renamed** (renaming would break the references in the register and in future documents). Everything new uses the scoped form.

**Where records live.** A decision that stands alone is its own file `ADR-<id>-<slug>.md` (the legacy form). A batch of related decisions raised in one phase may be kept in a register file; `architecture-decision-register.md` is the register for Phase 21 (`ADR-P21-001` ... `ADR-P21-011`).

## Status labels

| Label | Meaning | Evidence required |
|---|---|---|
| `PROPOSED` | written, not yet put to the owner | none |
| `NEEDS_USER_APPROVAL` | options and a recommendation exist; the owner must decide | none; it must not be implemented |
| `APPROVED` | owner approved | an explicit approval statement with date inside the record (and the approval log) |
| `REJECTED` | owner declined | explicit statement in the record |
| `SUPERSEDED` | replaced by a later record | pointer to the successor |

## Index

| Id | Title | Status | File |
|---|---|---|---|
| ADR-006 | Zero-budget deployment | APPROVED (legacy, "Accepted") | `ADR-006-zero-budget-deployment.md` |
| ADR-007 | Hybrid AI compute | APPROVED (legacy, "Accepted") | `ADR-007-hybrid-ai-compute.md` |
| ADR-P21-001 | SGAI-BKP01 address | APPROVED 2026-11-16 | register |
| ADR-P21-002 | Backup tool | APPROVED 2026-11-16 | register |
| ADR-P21-003 | SGAI-K8S01 resource profile | APPROVED 2026-11-16 | register |
| ADR-P21-004 | Hypervisor | APPROVED 2026-11-16 | register |
| ADR-P21-005 | AI01/MLO01 network zone | APPROVED 2026-11-16 | register |
| ADR-P21-006 | Missing firewall flows | APPROVED 2026-11-16 | register |
| ADR-P21-007 | Database access versus Compose | APPROVED 2026-11-16 | register |
| ADR-P21-008 | SEC01 / AUTO01 | APPROVED 2026-11-16 | register |
| ADR-P21-009 | Nginx names versus DNS | APPROVED 2026-11-16 | register |
| ADR-P21-010 | Direction of the backup flow (FW-004) | APPROVED 2026-12-01 | register |
| ADR-P21-011 | Restic adoption prerequisites | APPROVED 2026-12-01 (planning only) | register |
| ADR-P21-012 | SGAI-MON01 logging pipeline (Alloy, Loki access, Grafana edge) | APPROVED 2026-11-18 | register, section 15 |
| ADR-P21-013 | Agent-assisted infrastructure ontology (RDF/SHACL, deterministic agents) | NEEDS_USER_APPROVAL | register, section 16 |

Release and publication decisions (licence, history, trailers, personal data, branch name, supporting documents) are not architecture decisions; they are tracked as `REL-01` ... `REL-07` in `docs/project/public-repository-readiness.md`.
