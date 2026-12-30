# ADR 0009: Prove a cause by breaking a healthy copy the same way

**Status:** accepted, 30 Dec 2026. Extends [0004](0004-siding-verification.md) (testing the *fix* on a copy).

## Context

Agents now name the right cause often, and sound just as sure when they don't. Asking a second model, voting, or checking the story against call paths all judge *words*. The old plan recreated the fault only to
test the fix, and recreated the **known** one, which proves nothing about the diagnosis.

## Decision

A suspicion must be written as an **experiment** Pager can run. It is run on a copy built from the state *before* the incident, beside a second copy left alone. Then two failures are compared: which services, which signal,
which direction, how strong, in what order, with which kinds of error, along which calls.

- **Proven:** the copy failed like the real system, *and* more like it than any rival suspicion did, *and* taking the cause away healed the copy. The copy left alone stayed calm.
- **Not proven:** it failed differently, or not at all. **Can't tell:** two suspicions fit equally. **Can't be tried:** no experiment stands for it.
- Every proof names its level: this change · this kind of trouble here · here, but not why.
- Pager never learns how the incident was made. It may only try what an investigator suspects.

## Consequences

- If the same means cause and prove a fault, a match is a given. The exam uses other means on purpose and reports them apart (EVALS §2).
- The test itself can be wrong both ways, so both rates are measured on purpose (EVALS P3, P4) and shown beside every verdict.
- It costs minutes and a copy. It runs next to the first aid, not before it.
- Trouble that needs real load, real data or somebody else's service may not come back on a copy. The share is reported.
- Not new by itself: engineers reproduce bugs, Anduril searches for the fault that reproduces a failure, HockeyStack compares code errors in a sandbox. We credit them (REDTEAM §2).
