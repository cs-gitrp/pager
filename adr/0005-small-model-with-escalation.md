# ADR 0005: A trained small model with calibrated escalation

**Status:** accepted (planning), 24 Dec 2026

## Context

Running a frontier model on every alert costs money and sends telemetry outside the cluster. A CNCF team reported
small models failing in HolmesGPT's loop (invalid tool calls, empty responses). Pager's benchmark gives unlimited
labelled episodes and deterministic replay, which is exactly what RL training needs.

## Options

| Option | For | Against |
|---|---|---|
| Frontier only | Best single-model quality | Cost, data leaves the cluster, quota limits on free tiers |
| Untrained small model | Cheap | Fails the loop (CNCF report) |
| SFT only | Simple | Copies teacher habits; no outcome signal |
| **SFT + GRPO (reward = correct root cause) + calibrated escalation** | Learns this loop; cheap common cases; hard ones go up; self-host possible | Training compute on free T4s; reward design risk |

## Decision

Qwen3.5-4B (Apache-2.0) trained through Distill: rejection-sampled SFT, then GRPO in capsule-replay environments,
served on vLLM. An escalation calibrator decides hand-off to the bigger model: threshold by Learn-then-Test, a promise for seen kinds of fault only (30 Dec 2026).

## Consequences

- Measured as an operating point (EVALS P13): accuracy gap, escalation rate, cost.
- If training fails, the system still works (frontier + escalation path), and the failure is a FINDINGS entry.
- Couples Pager's small-model phase to Distill's readiness; fallback is plain TRL/Unsloth.
