# ADR 0013: An exam that is able to decide

**Status:** accepted, 30 Dec 2026. Replaces the statistics of [0007](0007-benchmark-split-by-fault-type.md).

## Context

Simulated before building (`docs/proof/`, `results/plan-check/`):

| The old plan | What it could show |
|---|---|
| 4 unseen kinds of fault, 10 runs each | The smallest possible p-value is 0.06. A real gain of 20 points is found 23% of the time with the bootstrap rule |
| Calibration error of 0.08 or less, 80 incidents, 15 bins | A perfect agent passes 2% of the time |
| 0 bad events in 50 | Only proves "below 5.8%" |
| Frontier models on free quotas | About 96 million tokens needed, 200,000 a day given per model |

## Decision

30 sealed kinds, 5 incidents each. Average per kind, then a sign-flip test across kinds. Every "never" gets its upper limit. Calibration is compared with what a perfect agent would score by luck. The main model is an open one we can run
as often as needed; stronger ones confirm the ranking on fewer incidents. The proof is measured without any AI. Rivals may stay silent exactly as often as Pager does, and voting and "every recent change tried" rule out the easy explanations.

## Consequences

- A gain of 20 points shows 86% of the time, 10 points only 34%. We don't promise small gains.
- Writing 60 kinds of fault is a large part of the work.
- The seal opens once. Anything learned from it goes into the next exam, not into this one.
