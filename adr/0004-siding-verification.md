# ADR 0004: Verify every fix on a siding (vcluster) before production

**Status:** accepted, 24 Dec 2026; extended by [0009](0009-prove-by-breaking-a-copy.md), which also proves the *cause*. A "siding" is now called **the copy**. In the exam a copy is a fresh machine; vcluster is the design for a real cluster. The warm pool for a 60-second demo is gone ([0014](0014-recorded-outage-live-questions.md)).

## Context

An agent's proposed fix may be wrong, or right for the wrong reason. Most outages come from changes, which are
usually reproducible from the same Git revision and flag state. We want evidence that the fix works before a human is
asked to approve it.

## Options

| Option | For | Against |
|---|---|---|
| Apply in production with approval only | Simple | The human must trust the model's reasoning alone |
| Separate permanent staging cluster | Realistic | Costly; drifts from production; slow to sync per incident |
| Ephemeral namespace copy | Cheap | Cluster-scoped objects (CRDs, ClusterRoles) can't be copied cleanly |
| **vcluster per test** | Full virtual cluster in a namespace; same manifests via ArgoCD; fast teardown; Apache-2.0 (**verify**) | Not identical to production data or scale; stateful systems need fixtures |

## Decision

vcluster sidings with a TTL, synced to the incident's Git revision and flag state, traffic replayed with k6, a
pre-registered SLO gate, and an explicit "untested" path (canary apply + approval) for faults a siding can't
reproduce. A warm pool keeps the demo inside 60 seconds.

## Consequences

- Gate precision and false-negative rate are measured (PB8, PB9), so the siding's value is a number, not a claim.
- Data stores in sidings use fixtures only; production data never enters a siding.
- Siding capacity is a scale limit (max concurrent sidings, queued).
