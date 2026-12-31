# Does the same fault fail the same way twice?

**Written 31 Dec 2026, before the first run.** Plan step 2. The marks below don't move; a miss is written down as a miss.

## The question

We break fresh copies of the shop in six ways, three copies each, and leave three copies alone. If two copies with the same fault don't look more alike than two with different faults, Pager has nothing to compare, and the plan changes ([REDTEAM](../product/REDTEAM.md) §1, killer 1).

## The runs: 21

| Name | What we do | Kind |
|---|---|---|
| `payment-release` | A release of payment that forgets one range of card numbers. A third of the cards are turned away | buggy release |
| `payment-link` | Everything from checkout to payment is dropped | blocked link |
| `recommendation-memory` | recommendation gets too little memory | limit too low |
| `database-slow` | Every answer of the product database comes late | slow store |
| `quote-release` | A release of quote that looks up a surcharge item by item, slowly | two different troubles |
| `quote-cpu` | quote gets too little processor | in one service |
| `none` | Nothing | left alone |

Each run is a fresh machine: 4 minutes to warm up, 10 calm, then the fault, 12 of trouble. Same strength every time, other traffic every time (its own seed, 30 visitors). Strengths were set on trial runs that don't count, so that each fault bites; how alike they came out was not looked at.

## The measure

The simple first pattern of [TRD](../product/TRD.md) §9.0, exactly as in `packages/pager-proof/pager_proof/pattern.py`. Per service, minute by minute: share of calls that fail, slowness (95th percentile), traffic, memory, restarts. A cell counts if it is
4 spreads or more from its own calm level, two minutes in a row. It holds direction, size and first minute. The distance between two failures is the average difference over all cells that moved in either, plus the share of service pairs that broke in the opposite order.

## The marks

1. **Two copies with the same fault are closer than two with different faults in at least 9 of 10 comparisons** (18 same pairs against 135 different ones).
2. **More than 10,000 shuffles of the labels ever reach.**
3. **The copies left alone stay calm:** nothing moves where customers would notice, and at most 2 stray cells in all.

All three, or step 2 has not passed. Two rounds of improvement are allowed, each written down here before it is run on **new** copies.

## What we added to the plan, and why

Mark 1 can be passed while failing at the hard part. Of the 135 different pairs only 9 set the two troubles in quote against each other: all 9 could be wrong and the score could still be above 0.9. So the hard pair is judged by itself:

- **Hard pair:** `quote-release` against `quote-cpu`, 6 same pairs against 9 different ones, same mark of 9 in 10.
- If the whole passes and the hard pair doesn't, building goes on, but Pager may not tell these two apart: its answer there is *can't tell*, until a better pattern passes on new copies.
- `payment-release` against `payment-link` (same victims, another cause) is reported the same way.

We also report how the score changes when any one run is left out, and which faults customers would have noticed.

## What this can't show

Both copies are broken by the same means and with the same strength. In the exam the strength must be guessed and the means differ ([EVALS](../product/EVALS.md) §2). Passing here is needed, not enough.

## Results

None yet.
