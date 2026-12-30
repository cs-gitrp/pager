# ADR 0002: Temporal for incident workflows

**Status:** accepted (planning), 24 Dec 2026

## Context

An incident runs for minutes to hours: investigation rounds, a siding test, a wait for human approval (up to 15 min),
a production apply, a burn-rate watch, maybe a rollback, then a postmortem. Workers will crash and restart. New alerts
arrive mid-investigation. Every step must appear in a timeline, exactly once.

## Options

| Option | For | Against |
|---|---|---|
| Celery/RQ + DB state machine | Familiar | We'd hand-build retries, timers, idempotency, resume, history; easy to get subtly wrong |
| Argo Workflows | K8s-native | Batch DAGs, poor at waiting on human signals and long-lived interactive state |
| LangGraph checkpoints | Agent-friendly | Checkpoints the agent graph, not the whole incident with timers, signals and side-effect activities |
| **Temporal** | Durable execution; signals (approve, new alerts), timers, retries, heartbeats; event history = timeline; MIT; Python SDK | One more system to run (dev server in prototype; cluster or Temporal Cloud in production) |

## Decision

Temporal. `IncidentWorkflow` per alert group; investigation, siding, apply and watch as activities with heartbeats and
idempotency keys; approvals and new alerts as signals; `state` and `timeline` as queries. The agent loop itself runs
inside an activity (LLM calls are non-deterministic and must not run in workflow code).

## Consequences

- Workflow code stays deterministic; versioning via Temporal's patching API when the workflow changes.
- The postmortem timeline is built from workflow history, so it can't drift from what happened.
- Kill-worker tests are part of CI (TRD §20).
