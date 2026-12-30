# ADR 0010: Try every fix on every recorded incident

**Status:** accepted, 30 Dec 2026

## Context

"The fix worked" says little if any restart would have worked. Whether an agent chose *well* can only be judged against what the other choices would have done. The nearest data set with that is simulated
([Bondaruk 2026](https://link.springer.com/article/10.1186/s13677-026-01037-7), 109,800 outcomes); others label fixes from how the fault was injected. We searched and found none from real copies.

## Decision

For every incident, rebuild the same broken state again and again and apply one fix each time: every fix in the list that could make sense, always including *do nothing*, *undo the latest change*, *restart*, one that is useless
and one that does harm. Save what customers would have felt, minute by minute, and whether anything new broke.

## Consequences

- A fix gets a price: how much longer people suffered than with the best one. Agents are judged by that (EVALS P10).
- The small model learns from outcomes instead of opinions (M1).
- On the site a visitor can pick any fix, also a bad one, and see what it really did.
- About 150 incidents x 8 fixes. At roughly 45 minutes a run that is 900 machine hours, 45 hours of waiting with 20 machines side by side, all free on a public repository. *(Estimate until step 1 gives the real time.)*
- Broken states must repeat well enough to compare. Each incident is broken 3 times with *do nothing* to know the noise.
