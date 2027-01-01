# On call, for real

Written on 1 January 2027, before the first live run. Plan steps 7 to 11, and a small version of step 29.

One button starts it ([oncall.yml](../../.github/workflows/oncall.yml)), and from then on nobody touches anything until one question is asked:

1. **A shop sells** on a machine of its own: the one that plays the real shop. Two harmless changes arrive, then one outage. Which one is sealed: the run shows a fingerprint at the start and opens it at the end. Nothing in the cluster tells a bad release
   from a harmless one, and which of the two releases on the shelf has the bug differs from run to run.
2. **The alert wakes Pager.** A plain rule that only sees what customers see: 3 more failures in 100, or 2.5 times as slow, two minutes in a row.
3. **The suspects.** HolmesGPT, unchanged and behind our gate, investigates a recording of the shop taken four minutes into the trouble, and names up to three. Pager adds what changed just before, up to three, and doesn't wait for the investigator to try those.
4. **Copies are broken**, each on a fresh machine, each by one suspected cause. One copy is left alone.
5. **The comparison** decides, by the marks below.
6. **Taking it away again** must heal the copy. Then five other fixes are tried, each on its own copy broken by the proven cause. Of those that heal it, Pager asks for the one that costs customers least on the way, then for the one that takes the cause away, and only then for the fastest.
7. **One question: may I?** The answer is given in GitHub's protected environment `production`, by its reviewer, and carries the fingerprint of this very plan. No job, and so no model, can give it.
8. **The fix is applied** to the real shop, which is watched for seven minutes. If it doesn't heal, what was changed is put back.

## The marks

Taken from the 24 runs of plan step 2 ([REPEAT.md](REPEAT.md)) and checked by a test on those runs. They don't move to make a live run look better; a change gets its reason here and counts from the next run on.

| | Run 1 | From run 2 on | |
|---|---|---|---|
| Same | 0.45 | **0.36** | A distance of this or less. All 18 pairs with the same fault are (the furthest 0.33), and none of the 126 pairs with different faults (the nearest 0.40), the hard pair left out |
| Close | 0.55 | **0.45** | Not enough: a second copy is broken, and the middle of the two counts |
| Lead | 0.20 | 0.20 | Every other suspect is at least this much further away. Otherwise: *can't tell* |
| The copy left alone | | | Nothing moves |
| Taken away again | | | Healed, by the rule of [FIXES.md](FIXES.md) |
| A fix helped | | | The same rule, eight minutes after the fix; on the real shop seven |

**Why the rule changed after run 1.** A sign that left its normal on one side only counted as entirely different. With about 65 calls a minute, a loss of a third lies right on the line between "moved" and "noise". In run 1 accounts and order emails lost that third in the real shop and
in both copies. The shop's eight quiet minutes happened to be bumpier, so there the same loss stayed just under the line, and two signs that agreed were counted as two that disagree.

- **The new rule.** The gap of such a sign is the part of the movement that the other side didn't show. If it showed none of it, the two are as different as before. Nothing in it can be set.
- **What it does on step 2's runs.** At the 10 quiet and 12 broken minutes of step 2, and at the 8 and 8, and 8 and 7, of a live run: every pair with the same fault is now closer than every pair with different ones, the hard pair left out. Before, two of the 18 were not, at step 2's length.
- **The marks had to become stricter with it.** At 0.45 the new rule would have let four wrong pairs pass. They were set again in the same way, between the furthest same pair and the nearest different one.
- **What that is worth.** The rule was changed after seeing a run, and the marks were taken from the runs they are checked on. Only new runs can show that it is better. Step 2's own score stays what it was: 0.958, by its own rule.

**How often it would be right on those runs,** with each broken run once as the real shop, over all three lengths ([the minutes](../../results/step2/minutes.json), checked by `test_the_marks_hold_on_the_runs_of_step_2`):

| | The true cause is among the suspects | It isn't |
|---|---|---|
| Four of the six faults | the right cause, 72 of 72 | no cause, 72 of 72 |
| The two in the quote service | *can't tell*, 36 of 36 | **the wrong cause, 36 of 36** |

**The hole that is left.** Two troubles in the quote service look the same. If only the wrong one of the two is suspected, Pager calls it proven. Taking it away on the real shop wouldn't heal it, so the fix would be put back, but the sentence "it was this" would have been false.
Until the map of look-alikes exists (plan step 23), the question says when no other trouble in the same part was tried.

**What isn't real yet.** The shop, its visitors and its outages are ours; no company runs on it. The investigator reads a recording of the shop, minutes old, not the shop itself. The model is a small open one on a machine without a graphics card, and slow.

## Runs

### 1. A bad release of card payments, 1 January 2027: stopped, no question asked

[Run 53128196302](https://github.com/cs-gitrp/pager/actions/runs/53128196302), at `878b871`, with the first rule.

| | |
|---|---|
| 11:14:30 UTC | The outage arrives, after two harmless changes |
| 11:16:31 | The alert wakes Pager, two minutes later |
| 12:06:05 | Pager stops: **"nearly, but not enough"**, and hands the shop over, still broken |

- **The cause was the release of card payments,** and Pager had it as a suspect. Two copies were broken that way, at 0.523 and 0.509, so *close*, and the middle of the two, 0.516, is not *same*. It did what it was told to and asked nothing. It was still a miss: the right cause was in its hands.
- **The innocent ones were cleared.** The release of shipping prices and the new memory limit of order emails did nothing to their copies, and the copy left alone stayed calm.
- **HolmesGPT with gpt-oss-20b** answered after six questions: a query without an index, errors from database timeouts, and a recent rollout that brought a slow query. None of the three names a part and a trouble that can be tried on a copy, and none is the cause.
- **A bug of ours cost about 20 minutes.** An order given when nothing else had changed was never sent, so the second copy sat waiting. Mended in `7c23766`, with a test.
