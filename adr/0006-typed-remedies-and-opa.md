# ADR 0006: Typed remedies through one gateway, decided by OPA

**Status:** accepted (planning), 24 Dec 2026

## Context

HolmesGPT has a Kubernetes remediation MCP toolset; letting a model run arbitrary `kubectl` is the fastest path to a
destroyed namespace, especially with injected text in logs.

## Options

| Option | For | Against |
|---|---|---|
| Free-form kubectl with approval | Flexible | Humans rubber-stamp; parameters can be anything; no inverse |
| Allow-listed verbs | Better | Still free parameters; no blast-radius model |
| **Typed catalogue + OPA + dry-run + inverse** | Every action has a schema, enum-checked targets, an undo, a blast radius, tests; policy is code with tests | New fix types need code and an ADR |

## Decision

A fixed catalogue (TRD §9.1). The remedy gateway is plain code (no LLM), holds the only write credentials (one scoped
service account per remedy type), asks OPA for every action, dry-runs server-side, applies, watches and inverts.
Gatekeeper in the target cluster is a second wall.

## Consequences

- Some real fixes (e.g., a code change) are out of scope for automation; Pager proposes them as text for a human.
- Policies and the RBAC matrix are tested in CI; any unsafe action is a release blocker (PB6).
