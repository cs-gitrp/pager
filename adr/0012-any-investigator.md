# ADR 0012: Any investigator can plug in, HolmesGPT comes first

**Status:** accepted, 30 Dec 2026. Refines [0001](0001-build-on-holmesgpt.md).

## Context

On 90 cases plain agents were right 65-77% of the time, hand-built investigation agents 16-53% ([2610.35767](https://arxiv.org/abs/2610.35767)). HolmesGPT's own team tried a hypothesis tool and dropped it. Our board, specialists
and planner may well lose to a simple loop.

## Decision

An investigator is anything that takes an incident and returns up to three suspects with an experiment each. Four are kept: **stock HolmesGPT** (ships, main line of the exam), a **bare loop**, **Claude Code**, and **our board**.
Each runs alone and with the proof. HolmesGPT's loop isn't changed; its answer is turned into experiments by a second, tool-less call.

## Consequences

- The value of Pager is one number per investigator, and it survives when agents get better.
- Our board has to earn its place. If the bare loop wins, the page says so and the bare loop ships.
- HolmesGPT 0.50 allows it without patching: own `ToolExecutor` and `ToolCallingLLM`, every tool wrapped (TRD §1).
