# On call, for real

Written on 1 January 2027, before the first live run. Plan steps 7 to 11, and a small version of step 29.

One button starts it ([oncall.yml](../../.github/workflows/oncall.yml)), and from then on nobody touches anything until one question is asked:

1. **A shop sells** on a machine of its own: the one that plays the real shop. Two harmless changes and one outage arrive. Which one is sealed: the run shows a fingerprint at the start and opens it at the end. Nothing in the cluster tells a bad release
   from a harmless one, and which of the two releases on the shelf has the bug differs from run to run.
2. **The alert wakes Pager.** A plain rule that only sees what customers see: 3 more failures in 100, or 2.5 times as slow, two minutes in a row.
3. **The suspects.** HolmesGPT, unchanged and behind our gate, investigates a recording of the shop taken four minutes into the trouble, and names up to three. Pager adds what changed just before, up to three, and doesn't wait for the investigator to try those.
4. **Copies are broken**, each on a fresh machine, each by one suspected cause. One copy is left alone.
5. **The comparison** decides, by the marks below.
6. **Taking it away again** must heal the copy. Then five other fixes are tried, each on its own copy broken by the proven cause. Of those that heal it, Pager asks for the one that costs customers least on the way, then for the one that takes the cause away, and only then for the fastest.
7. **One question: may I?** The answer is given in GitHub's protected environment `production`, by its reviewer, and carries the fingerprint of this very plan. No job, and so no model, can give it.
8. **The fix is applied** to the real shop, which is watched for seven minutes. If it doesn't heal, what was changed is put back.

**From run 3 on, also:**

- **A change that really happened and is proven is asked about at once.** Run 2 had its cause and a fix that heals, and waited for a slow model. The question says that the investigator hasn't answered yet, and if it names something else later, that stands beside the question.
- **The bad change is no longer always the last one.** In runs 1 and 2 it was, by the way we had built them, so the simplest thing anybody does on call, *undo the last change*, would have been right both times. Now a harmless change may also arrive just after the outage. From run 3 on, what undoing the last change would have done is written beside each run.
- **Only what was changed in the shop can be undone there.** If the cause is Pager's own idea (*too little processor*), its copy is healed by taking our limit off again, and that proves the cause. But the real shop has no such change to take back: "undo" would have rolled back the last release of that part, maybe an innocent one.
  So such an undo is marked as meant for the copy, the gate refuses it, and another fix that healed a copy is asked for. Without one, nothing is asked. Found by reading the code, before it ever happened.

## The marks

Taken from the 24 runs of plan step 2 ([REPEAT.md](REPEAT.md)) and checked by a test on those runs. They don't move to make a live run look better; a change gets its reason here and counts from the next run on.

| | Run 1 | From run 2 on | |
|---|---|---|---|
| **The accused part itself** | | from run 3: **0.5** | It answers its callers the same way: how long all its calls took, and how many failed, each at most half a movement apart. See "the second question" below |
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

**The hole this left.** Two troubles in the quote service look the same. If only the wrong one of the two is suspected, Pager calls it proven. Taking it away on the real shop wouldn't heal it, so the fix would be put back, but the sentence "it was this" would have been false.
It is the worst thing Pager can say, so it was mended before anything else was shown.

## The second question, from run 3 on

*Does the accused part itself fail the same way?* The distance is an average over everybody who suffers, and around the quote service everybody suffers alike: the orders stop. What differs is in the quotes themselves. Without processor time a few of their calls wait about a second and **the middle one is as quick as ever,
1 ms in all 36 minutes**; with the bad release **the middle one takes about a second, in all 36**. Both were always recorded. We only compared the slowest.

- **The rule.** For the part the copy was broken at (for a line, both ends): its errors, and its slowness at every cut that rests on enough calls, in a typical minute of trouble. Each may differ by at most half of the larger movement. On step 2's runs the same trouble differs by 0.35 at most, another trouble in the same part by 1.0 every time.
- **Right part, wrong trouble** is now an answer of its own. It can't be the cause, and it doesn't stand in the way of one. Pager then tries what else can go wrong in that part (too little processor, too little memory) without waiting for anybody to name it.
- **What may be named.** The trouble is named only if it happened in the shop (a change) and a copy with it does the same. Otherwise only the part: what the copy got was made up by us.
- **What it can't see.** A part that nobody calls, such as a database, or one whose typical call stays quick, can't be asked. And it was tried at one strength each: a starved processor might look like the bad release at some other strength. That is being tried next.

| On step 2's runs, all three lengths | The true cause is among the suspects | It isn't |
|---|---|---|
| Four of the six faults | the right cause, 72 of 72 | no cause, 72 of 72 |
| The two in the quote service | the right cause, **36 of 36** (was: *can't tell*) | no cause, **36 of 36** (was: the wrong one) |

**These are the runs it was found on, so this proves little.** What counts is new ones. *Written on 1 January 2027, 13:01 UTC, while four fresh machines were still recording ([run 53140279711](https://github.com/cs-gitrp/pager/actions/runs/53140279711): the two quote faults, the blocked line, the slow database, other traffic):*
each of the four once as the real shop, step 2's runs as the copies. **We expect** the right cause in 36 of 36 when it is suspected, no cause in 36 of 36 when it isn't, and nothing will be changed in the rule before the answer stands here.

**The answer, 13:19 UTC: wrong on the first count, right on the second.** Counted like the table above, with the rule unchanged ([the minutes](../../results/live/fresh-1-minutes.json), [the misses](../../results/live/prediction-1.json)):

| Four fresh recordings, all three lengths | Expected | Came out |
|---|---|---|
| The true cause is among the suspects | the right cause, 36 of 36 | the right cause, **27 of 36**; no cause, 9 |
| It isn't | no cause, 36 of 36 | no cause, **36 of 36** |

- **All nine misses are the starved quote service**, and all nine are silence, not a false *it was this*: "right part, another trouble", at a distance of 0.07 to 0.15.
- **Why.** Starved like that, about one call in four is slow. The rule looks at the call one in four from the top, so each minute it lands on a slow one or a quick one: 740 ms or 1.7 ms. In the fresh run 6 of 12 minutes were slow, in step 2's first copy 4 of 12, and the middle minute falls on different sides. We measured where a line falls, and not how many calls are slow.
- **So the third rule is not fit for use**, though it fails on the safe side. The next version counts the slow calls themselves. It will be found on these runs and on step 2's, so it, too, gets a prediction on recordings that don't exist yet.

### The fourth version, and its prediction

*Of 100 calls to the accused part, how many would have to take another time to turn one shop into the other?* All its calls over the whole outage are put side by side, with no cut to fall on the wrong side of. Starved, the quote service is slow in 19, 20, 21 and 23 of 100 calls, four runs out of four;
with the bad release in 100 of 100, four out of four.

- **The rule.** What differs may be at most half of what changed from a quiet day, the same mark as before; the same for how many calls fail. A difference that chance alone explains counts as none. A part with fewer than 50 calls, or one that answers as ever on both sides, can't be asked.
- **On the 22 recordings it was found on:** the same trouble differs by 0.16 at most, another trouble in the same part by 0.71 at least. The right cause each time it was suspected (144 of 144), and no cause each time it wasn't (66 of 66).

**How we count, corrected.** When the true trouble isn't suspected there is no copy of it to choose, so that question doesn't change with the copy. The tables above still asked it once per copy: their 36 of 36 on the fresh recordings is 12 separate questions, and 72 and 36 on step 2's runs are 36 and 18. None of the answers changes.
And lengths and copies are not new evidence: what counts as new is the number of recordings, four there, eleven here.

**The prediction,** *written on 1 January 2027, 13:28 UTC, before any of these machines was started.* Step 2's recordings are the copies, the three lengths as before.

| New recordings, each once as the real shop | We expect |
|---|---|
| **All six faults again**, as strong as before, with other visitors | the right cause in 54 of 54 when it is suspected (6 recordings, 3 copies, 3 lengths); no cause in 18 of 18 when it isn't (6 recordings, 3 lengths) |
| **Five at another strength**: the quote service with 400, 700, 1000 and 2200 µs of processor a second instead of 1500, and its bad release doing a third of the needless work | no cause in 15 of 15 when the true trouble isn't among the suspects |
| The same five, when the true trouble is suspected at its usual strength | no expectation; we want to know how far a strength may be off |

**Where it will break, if it does:** the shop starved hardest. At 400 µs nearly every call may have to wait, and then it could pass for the bad release. We look for that on purpose. The rule doesn't change before the answer stands here.

**The answer, 14:23 UTC: right at the strength it was made for, wrong once at another.** The rule unchanged, every question counted once ([the minutes](../../results/live/fresh-2.json), [every question](../../results/live/prediction-2.json), [the program](predict.py)):

| Nine new recordings, all three lengths | Expected | Came out |
|---|---|---|
| All six faults again, the true cause suspected | the right cause, 54 of 54 | **54 of 54** |
| The same, not suspected | no cause, 18 of 18 | **18 of 18** |
| Another strength, the true trouble not suspected | no cause, 15 of 15 | **8 of 9. Once the wrong cause** |
| Another strength, suspected at its usual one | no expectation | no cause 24 of 27, the wrong one 3 of 27 |

- **Two of the eleven can't exist.** With 400 and 700 µs a second the kernel refuses: it gives a part at least a millisecond. So that line has 9 questions and not 15. We didn't put easier ones in their place.
- **The false "it was this"** is where we looked for it: the quote service starved hardest, with 1000 µs. At 8 and 7 minutes, 53 of its 100 calls are slow; with the bad release all are. What differs is 47 of 100, and the mark is half. At the other two lengths it was just over: 0.51 and 0.50.
- **A stricter mark would hide it, not cure it.** Starved a little harder still, every call would be slow in both. How calls go says that a part is slow, not why. What tells them apart is what the part *waits* for, and nothing recorded that. Kubernetes does, for processor, memory and disk. From 14:16 UTC on the shop records it.
- **Another strength is mostly not recognised,** which is the safe side: a copy must be broken about as hard as the shop. For a change that really happened that is given: the copy gets the very same change.

### The fifth version, and its prediction

*What does the accused part stand waiting for?* The kernel counts for how much of the time a part is ready to work and can't, because it has to wait for the processor, for memory or for the disk. Since 14:16 UTC on 1 January the shop records it. In ten trials, one after the other on two machines
([run 53150407673](https://github.com/cs-gitrp/pager/actions/runs/53150407673)):

| | The quote service waits for the processor |
|---|---|
| Starved, with 2200, 1500 and 1000 µs a second | 90 to 94, 93 to 96 and 71 to 97 % of the time |
| Its bad release, with a third of the needless work and with all of it | 0 % |
| The four other faults, and none | no part waits more than 2 %, and nothing ever waits for memory or the disk |

- **The rule.** As before, and now also: what the accused part waits for may differ by at most half of the larger, the same mark as for its calls. Less than 5 % of the time is nothing. If one of the two recordings doesn't have it, it isn't asked.
- **What it can't tell.** Why there was no processor to have: a limit that is too low and a greedy neighbour may look alike. That belongs to the map of look-alikes, step 23.

**The prediction,** *written on 1 January 2027, 14:50 UTC, before any of these machines was started; the program that judges it stands beside it.* Twenty new recordings. Older ones don't have the new measure, so the copies are the new ones themselves.

| New recordings, each once as the real shop, all three lengths | We expect |
|---|---|
| **All six faults twice**, as strong as before, with other visitors | the right cause in 36 of 36 when it is suspected (12 recordings, the one other copy, 3 lengths); no cause in 36 of 36 when it isn't |
| **Eight at another strength**: the quote service with 1000, 1200 and 2200 µs; its bad release doing a third and twice of the needless work; suggestions with 100 MB instead of 110; the product database half as slow and twice as slow | no cause in 24 of 24 when the true trouble isn't among the suspects |
| The same eight, suspected at their usual strength | the right cause or none in 48 of 48, **never a wrong one**. How often it is right we don't know |

**Where it will break, if it does:** not in the quote service any more. Rather where the accused part can't be asked at all: nobody measures the calls to the database, and suggestions that run out of memory answer as ever in between. There the distance alone decides. The rule doesn't change before the answer stands here.

**The answer** ([prediction-3.json](../../results/live/prediction-3.json), runs [53154461021](https://github.com/cs-gitrp/pager/actions/runs/53154461021) and [53154470728](https://github.com/cs-gitrp/pager/actions/runs/53154470728), all 20 recordings made, none left out): **every line came true.**

| | Predicted | Found |
|---|---|---|
| As strong as before, the true trouble suspected | right 36 of 36 | **right 36 of 36** |
| As strong as before, not suspected | no cause 36 of 36 | **no cause 36 of 36** |
| Another strength, not suspected | no cause 24 of 24 | **no cause 24 of 24** |
| Another strength, suspected at the usual one | right or none 48 of 48, never wrong | **right 30, none 18, wrong 0** |
| A healthy shop called unlike another one (the check of the next section) | not predicted here | 0 of 750 pairs |

- **What this is worth.** The three lengths and the two copies ask about the same recordings again, so it is 20 separate troubles, not 144. No wrong cause in 20 still allows for up to one in seven (95 %). And all of them are of the six kinds we made ourselves.
- **Where it stays silent:** the database twice as slow, the quote service with 2200 µs instead of 1500, and its bad release doing a third of the work. The same trouble, but so much stronger or weaker that the copy looks different. Silence is the right answer there, and not a helpful one. Next: try the accused trouble at two or three strengths before giving it up, as the distance tells which way to go.
- **The rule stays as it is** until there is a reason from new data.

## Was the copy like the shop before it was broken? From run 3 on

The copy that is left alone shows that nothing happens by itself. It doesn't show that the copies were the same shop to begin with, and nothing checked that. Now each copy's calm minutes are laid beside the real shop's, before its trouble counts ([the rule](../../packages/pager-oncall/pager_oncall/alike.py)):

| | Between any two of 28 healthy shops (378 pairs) | The mark |
|---|---|---|
| Calls a minute, in any part | at most 1.25 times as many | 1.5 times |
| Calls that fail | none | 2 more in 100 |
| The typical call, and the slowest in twenty | at most 14 ms apart | twice as long *and* 20 ms more |
| The version of each part | the same | the same, but for what was changed in the shop |

A copy beyond a mark doesn't count: another takes its place, and if none is like the shop, Pager stops and says so. Tried the other way round, it finds every one of our 22 recorded troubles when it is put in the place of the calm, a shop with four visitors in ten missing, and one without its order emails.
It misses a shop with two in ten missing, and it was written after live runs 1 and 2, whose 20 copies all pass.

**The prediction,** *written on 1 January 2027, 13:35 UTC, before any of these recordings could be read:* none of the eleven new ones above is called unlike any of the 28 (308 pairs), nor unlike each other (55).

**The answer:** as expected, for the nine that could be made: none of 252 pairs with the 28, none of 36 with each other.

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

### 2. Another bad release of card payments, 1 January 2027: proven, and asked

[Run 53137263887](https://github.com/cs-gitrp/pager/actions/runs/53137263887), at `4cf7def`, with the second rule.

| | |
|---|---|
| 12:38:31 UTC | The outage arrives, among two harmless changes: a release of shipping prices and a new memory limit for order emails |
| 12:40:31 | The alert wakes Pager: up to 30 % of checkouts fail |
| 13:05:53 | One copy with the release of card payments fails like the shop: 0.088 apart, 5 of 5 signs the same. Pager starts trying fixes there |
| 13:06:27 | The two harmless changes do nothing to their copies |
| 13:34:15 | HolmesGPT with gpt-oss-20b answers, after 52 minutes |
| 13:42:58 | Its idea, a slow database, has been tried too: 0 of 10 signs the same. **Pager asks for one thing: may I undo release 3.2.2 of card payments?** |
| 15:13:03 | Nobody has answered for 90 minutes. The question runs out. The shop is as broken as before, and untouched |

- **Right, and for the right reason.** The sealed envelope, opened at the end, says so too, and its checksum is the one shown at the start. (This outage was chosen by hand, so it was no surprise to us. Pager wasn't told.) Of seven answers tried on copies, only undoing the release healed it. Restarting card payments made it worse: 48 of 100 checkouts failed for a while, instead of 30.
- **The investigator was wrong,** and sure of itself. It named the database three times and quoted a log line it had never seen ([F-0015](../product/FINDINGS.md)). The copy broken its way looked nothing like the shop.
- **It took 62 minutes, far too long.** The cause was proven after 25. For the other 37 Pager waited for the investigator, on a machine without a graphics card. From run 3 on it doesn't wait any more once a change that really happened is proven.
- **Simply undoing the last change would have helped here as well.** This run shows that the whole way works, not that Pager beats a simple rule. That needs outages where the last change is innocent.
- **Where the 64 minutes went,** counted from the second the shop broke ([stages.json](../../results/live/stages.json), made by [stages.py](stages.py) from the run's own diary):

  | Stage | Minutes | |
  |---|---|---|
  | The shop breaks, until the alert | 2.0 | |
  | Until the first healthy copy is ready | 16.6 | the next thing to shorten: copies that stand ready beforehand |
  | Until the cause is proven on a copy | 8.8 | eight minutes of it are the trouble itself, which has to show |
  | Until the last of six fixes is tried | 14.2 | several at once already |
  | Until the question | 22.9 | waiting for the investigator. Gone from run 3 on |

- **What it cost:** about 850 minutes on 13 free machines, beside the one that plays the shop.
- **Checked afterwards:** a fresh agent read the engine, looking for ways to make it do harm, and found ten. None did harm in this run, and they are closed for run 3, but for one ([F-0016](../product/FINDINGS.md)).
