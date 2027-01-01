# Does the same fault fail the same way twice?

**Written 31 Dec 2026, before the first counted run.** Plan step 2. The marks below don't move; a miss is written down as a miss.
What changed since the first draft, and why, is in [Before it counted](#before-it-counted).

## The question

We break fresh copies of the shop in six ways, three copies each, and leave three copies alone. If two copies with the same fault don't look more alike than two with different faults, Pager has nothing to compare, and the plan changes ([REDTEAM](../product/REDTEAM.md) §1, killer 1).

## The runs: 24

| Name | What we do | Kind |
|---|---|---|
| `payment-release` | A release of payment that forgets one range of card numbers. A third of the cards are turned away | buggy release |
| `payment-link` | Everything from checkout to payment is dropped, right after a harmless release of payment | blocked link |
| `recommendation-memory` | recommendation gets 110 MB of memory; it needs about 160 | limit too low |
| `database-slow` | Every answer of the product database comes 120 ms late | slow store |
| `quote-release` | A release of quote that looks up a surcharge item by item, 150 ms each | two different troubles |
| `quote-cpu` | quote gets 1.5 ms of processor a second, right after a harmless release of quote. Done on the machine underneath, where nothing inside the shop shows it | in one service |
| `none` | Nothing | left alone |
| `quote-same` | A release of quote that changes nothing | touched, not broken |

Each run is a fresh machine: 4 minutes to warm up, 10 calm, then the fault, 12 of trouble. Same strength every time, other traffic every time (its own seed, 90 visitors). Strengths are set on trials and a rehearsal that don't count, so that each fault bites.
The rehearsal has one copy of each fault at its final strength. Only the release of payment was rehearsed twice, the second time to test how a run is packed; those two were not compared.

**Runs that go wrong.**
- A run that stops before its measurements are saved (the shop never sold, or more than 2 minutes have no measurement) is started again with the same seed. A run that finished is never started again.
- The verdict is *void*, and no score is given, unless there are exactly three finished runs of all eight kinds, and every broken run shows its fault where it must: in the service it was aimed at, or in its caller where that service can't see its own trouble. The database reports no calls, so there it is `product-catalog`, which reads from it. A quote service short of processor answers quickly once it gets to a call; the queue forms outside it, so there it is `shipping`. For the blocked link it is `checkout`.
- **What a void costs.** If runs are missing, only those are run. If a fault didn't show where it must, its strength may be changed, but that uses up one of the two rounds of improvement, and all 24 are run again. Every void is written down here.

## The measure

The simple first pattern of [TRD](../product/TRD.md) §9.0, exactly as in `packages/pager-proof/pager_proof/pattern.py`. Per service, minute by minute: share of calls that fail, slowness, traffic, memory, restarts. Only the shop's own 18 parts; not our measuring tools.

- **It moved** if it is 4 spreads or more from its own calm level, two minutes in a row (a restart: one minute). The calm level is the median of the 10 calm minutes. The spread is never taken smaller than 1 in 100 calls for errors, a tenth for slowness and traffic, 4% for memory.
- **Slowness** is the time under which 95 of 100 calls stay, if the service gets 100 calls a minute or more; 75 of 100 from 20 calls; the middle one from 10; below that, none. So in a usual calm minute at least five calls lie beyond it. Everything under 10 ms counts as 10 ms.
- **Memory** counts only when it grows. Less memory means that a fresh pod took over.
- **A cell** holds direction, size and first minute. Size is how far from normal it is in a typical bad minute: share of calls for errors, doublings for the rest.
- **The distance** between two failures is the average difference over all cells that moved in either, plus the share of service pairs that broke in the opposite order. Half of a cell's difference is size (entirely different at half of all calls, or 8 times), half is time
  (entirely different at 5 minutes). Two copies that show nothing have nothing in common.

## The marks

1. **Two copies with the same fault are closer than two with different faults in at least 9 of 10 comparisons** (18 same pairs against 135 different ones).
2. **More than 10,000 shuffles of the labels ever reach.**
3. **The copies left alone stay calm:** nothing moves where customers would notice (shop pages, front door, checkout), and at most 2 stray cells in all three together.

All three, or step 2 has not passed. Mark 2 adds little once mark 1 holds: in ten made-up experiments no shuffle came above 0.80. Two rounds of improvement are allowed, each written down here before it is run on **new** copies.

## What we added to the plan, and why

Mark 1 can be passed while failing at the hard part. Of the 135 different pairs only 9 set the two troubles in quote against each other: all 9 could be wrong and the score could still be above 0.9. So the hard pair is judged by itself:

- **Hard pair:** `quote-release` against `quote-cpu`, 6 same pairs against 9 different ones, same mark of 9 in 10.
- If the whole passes and the hard pair doesn't, building goes on, but Pager may not tell these two apart: its answer there is *can't tell*, until a better pattern passes on new copies.
- **We expect to miss this one.** Both faults jam quote, so everything after it fails alike, and only quote's own slowness differs: one cell in about 16. In made-up runs the pair reached 0.9 one time in nine. We run it anyway, because it shows how fine the first measure really is.
- `payment-release` against `payment-link` (same victims, another cause) is reported the same way.
- **The lazy measure:** the same score using only *which services moved*. Six faults in five services can be told apart by name alone much of the time (0.87 in a simulation), so our score means little without this one beside it.
  If the lazy measure reaches 0.9 too, step 2 has still passed, because the faults do repeat, but we claim nothing for the finer measure from the whole; only pairs that hit the same services can show it is worth having.
- **Touched, not broken:** the three harmless releases are held to mark 3 as well. If they miss it, the pattern mistakes a new pod for a fault, and that must be mended before any experiment that puts a release back is believed.

We also report how the score changes when any one run is left out, and which faults customers would have noticed.

## What this can't show

Both copies are broken by the same means and with the same strength. In the exam the strength must be guessed and the means differ ([EVALS](../product/EVALS.md) §2). Passing here is needed, not enough.

## Before it counted

All of this was changed on 31 Dec 2026, after the first draft and trials and before any counted run. The three marks are the same. A fresh agent was asked to break the test, and did:

| What was wrong | How it could have fooled us | Now |
|---|---|---|
| Whatever had arrived was judged | 14 of 21 runs, one fault missing, still "passed" | Void unless complete |
| Two failures that show nothing counted as the same | With a fault that does nothing it "passed" 2 times in 3 | They have nothing in common, and the verdict is void |
| Our own measuring tools were compared too | The trace store's memory jumps by itself | The shop's 18 parts only |
| The slowest 5% of 25 calls is one call | Checkout looked 7 times slower with nothing wrong, shipping 25 times | The cut depends on the traffic; three times the visitors |
| One quote fault replaced the pod, the other didn't | The hard pair could be told apart by the touch, not the trouble | Both come with a new pod; harmless releases as a control |
| Size was divided by the calm spread, then put on a log scale twice | 1 s and 10 s looked nearly alike | Plain doublings |
| No measurements read as no customers | A stopped collector would look like a dead shop | Blank minutes stay blank; more than 2 and the run is void |
| One quote fault made orders slow, the other made them fail | Size alone would tell the hard pair apart | Both strong enough that orders fail |
| The draft said 2 stray cells in all, the judge allowed 2 per copy | An easier mark than the written one | As written |

## Results

**Passed, 31 Dec 2026, in the first round.** All 24 runs finished, none was repeated and nothing was changed. Everything below is in [`results/step2/repeat.json`](../../results/step2/repeat.json), from
[run 52934296385](https://github.com/cs-gitrp/pager/actions/runs/52934296385) at the frozen version (`step2-frozen`). Judged again on another computer from the recorded minutes: the same to 14 decimals.

| Mark | Needed | Got | |
|---|---|---|---|
| 1. Same fault closer than different faults | 0.90 | **0.958** (2,328 of 2,430 comparisons) | passed |
| 2. Above every shuffle of the labels | the best of 10,000 | 0.958 against 0.807 | passed |
| 3. Copies left alone stay calm | 2 stray cells at most, none at the customers | **0** in three copies | passed |

| Reported beside it | Got | What it means |
|---|---|---|
| Hard pair, two troubles in quote | **0.796**, below 0.90 | **Missed, as we expected.** Pager answers *can't tell* between these two until a better pattern passes on new copies |
| Release of payment against blocked line to payment | 1.00 | Same victims, told apart every time. Names alone: 0.94 |
| The lazy measure, names only | **0.905** | It reaches 0.9 too. So, as written before: the faults do repeat, but the whole score proves nothing for the finer measure |
| Harmless releases | 0 stray cells in three copies | A new pod isn't mistaken for a fault |
| Any one run left out | 0.951 at worst | It doesn't hang on one run |
| Faults the customers noticed | 18 of 18 | |

**Where the 102 lost comparisons went:** 78 to pairs of the two quote faults, which look alike; 24 to the blocked line and a quote fault, because both stop every order.

**What the numbers also show, found afterwards and not part of the test:**

- **How far 0.958 could lie off** (added 1 Jan 2027, [how](range.py), [numbers](../../results/step2/range.json)): **0.88 to 1.00.** The 2,430 comparisons come from 18 runs of 6 faults and lean on each other, so whole faults were drawn again, 10,000 times; 5 draws in 100 fall under the mark. With any one fault left out it is 0.938 at worst.
  Our lead over the lazy measure is somewhere between nothing and 0.20. Six faults are few; the exam's answer will rest on more.
- **Our order of events is nearly empty.** 144 of 172 signs begin in the very first minute, so *which part went first* hardly counted. What was compared is what moved, which way, and how much. The recordings also hold 15-second readings; a finer clock comes with the next pattern.
- **A failure with few signs is fragile.** The bad payment release moves only two things. In copy 2 two weaker ones crossed the line as well (fewer order emails, fewer fraud checks), and that alone made it look half different from its twins.
- **One fault, two courses.** Under the slow database, the database restarted by itself in two copies of three. With too little memory for suggestions, the slowest pages took up to 56 seconds in the first three minutes of one copy; in the other two they stayed as quick as before.
- **Only one sign separates the hard pair:** quote is slow by its own clock after the bad release, and never when it is starved. One sign in about sixteen, and the measure gives it no more weight than any other.

**What follows.** The plan goes on. The hard pair is work for steps 21 and 23.
