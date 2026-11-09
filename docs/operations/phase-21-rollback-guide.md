# Phase 21 Rollback Guide

## Deployed local ML demo

The batch process exits after artifact creation; no service remains running. To remove generated artifacts, first verify the exact repository path is `ai/phase-21-demo/artifacts/` and that it contains only synthetic demo files. Do not use broad cleanup commands.

## Awaiting Docker services

No rollback is needed because no Docker resources were created. If an approved future deployment creates a named `sgai-*` service, use the exact compose `stop` command recorded in `operations/phase-21/service-registry.json`; never use prune, wildcard removal or volume deletion without a scoped approval.
