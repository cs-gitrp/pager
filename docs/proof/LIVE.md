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

| | |
|---|---|
| Same | A distance of 0.45 or less: 16 of the 18 pairs with the same fault, and none of the 126 pairs with different faults (nearest: 0.469), the hard pair left out |
| Close | Up to 0.55. Not enough: a second copy is broken, and the middle of the two counts |
| Lead | Every other suspect is at least 0.20 further away. Otherwise: *can't tell* |
| The copy left alone | Nothing moves |
| Taken away again | Healed, by the rule of [FIXES.md](FIXES.md) |
| A fix helped | The same rule, eight minutes after the fix; on the real shop seven |

**Known before the start.** The two troubles in the quote service look the same (step 2's hard pair), so for those the right outcome is *can't tell* or *not proven*. On step 2's runs the marks would have named the right cause in 20 of 36 tries, no cause in 16, a wrong one never.
12 of the 16 are that hard pair. That says how the marks fit the runs they were taken from, not how they do on new ones.

**What isn't real yet.** The shop, its visitors and its outages are ours; no company runs on it. The investigator reads a recording of the shop, minutes old, not the shop itself. The model is a small open one on a machine without a graphics card, and slow.

## Runs

None yet.
