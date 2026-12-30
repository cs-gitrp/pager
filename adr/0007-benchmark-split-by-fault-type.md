# ADR 0007: Split the benchmark by fault type, and record episodes as replayable capsules

**Status:** the capsules stand. The split, the fault list and the statistics are replaced by [0011](0011-hide-how-we-break-things.md) and [0013](0013-an-exam-that-can-decide.md), 30 Dec 2026.

## Context

If train and test contain the same fault mechanisms, a trained model or tuned prompt can memorise signatures and look
far better than it is. Live episodes are slow (~15-20 min each) and free LLM quotas are small.

## Decision

1. **Split by family and mechanism**, not by episode: held-out families (contention, telemetry faults, access
   misconfig) and held-out mechanisms (DNSChaos, TimeChaos, `valkeyMemoryPressure`, `kafkaConsumerDead`). The split
   file is hashed and committed before any training; skills are written from train/dev only, with a checklist.
2. **Capsules:** every live episode is recorded (metrics snapshot, logs, traces, K8s state, changes, alerts, agent
   events) and replayable without a cluster, for frontier arms on quota, RL environments and the demo's replay mode.
   Replay fidelity is measured each release.
3. **Distractors and controls** in every run: benign changes, no-incident windows, compound faults.

## Consequences

- Held-out numbers will be lower and noisier; reported with cluster-bootstrap intervals.
- Capsule storage grows (estimate 20-80 MB each, measure); published on the HF Hub after a secrets/PII scan.
- Capsules double as HolmesGPT eval fixtures (upstream contribution).
