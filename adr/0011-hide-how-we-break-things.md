# ADR 0011: The agent can't see how we break things

**Status:** accepted, 30 Dec 2026. Changes [0007](0007-benchmark-split-by-fault-type.md).

## Context

The demo breaks itself with flags named after the failure (`paymentFailure`), writes them into traces and error texts, and the old agent could read the flag log. "The cause is flag `paymentFailure`" is reading, not diagnosing.
Chaos tools leave objects with telling names too. [ITBench](https://github.com/itbench-hub/ITBench/blob/HEAD/documentation/library/archive.md) archived both kinds because the fix is always the same.
[TriFleetRCA](https://arxiv.org/abs/2609.23766) withdrew its own numbers over a leak worth 10 to 14 points.

## Decision

1. **Faults arrive the way they do in life.** A release with a real bug, a wrong value, a limit, a blocked connection, through the same Git and rollout as everything else, with an ordinary message.
2. **Trouble from outside** (slow disk, lost packets, clock) is made from the machine underneath, where the agent has no eyes. No Chaos Mesh objects in the cluster it can list.
3. **Plain names everywhere:** flags, texts, labels, namespaces, timings. The patches to the shop are public and small.
4. **Innocent changes** happen near every incident, flags included.
5. **A cheater keeps us honest:** a script that reads only names and change times must do no better than guessing, or the incident isn't used.
6. The original, leaky version is kept as a *second* set, to publish what the leak is worth.

## Consequences

- `chaos.stop` is no longer a fix, and chaos experiments are no longer a "change" the ranker can see.
- Thirty kinds of fault are real little patches, not switches. More work, and the most useful part of the bench to others.
