# Pager: what was decided, in short

**30 Dec 2026. Where another document disagrees with this page, this page wins.** Reasons are in the [ADRs](../../adr/); the arguments against are in [REDTEAM](REDTEAM.md).

## What Pager is

> **An AI on-call engineer.** When something breaks, the alert wakes Pager, not you. It investigates by itself. Then it does what a careful engineer would:
> it **breaks a healthy copy the same way** to see if it was right. If the copy fails differently, it was wrong and looks further. It tries the fixes on the
> copy, and comes to you once, with the proven cause, the fix that worked, and one question: *may I?*

*Break it twice, fix it once.* Finding a likely cause is no longer rare: plain AI agents do it well now. Knowing whether to **believe** it is what is missing,
and it is the only reason anyone would let an AI work alone at night. The proof is what makes it autonomous, not a replacement for that.

## The decisions

| # | Decided | Instead of (24 Dec) | Why | Record |
|---|---|---|---|---|
| 1 | **The proof is what makes it special.** Every suspected cause is turned into an experiment and run on a copy | A cleverer investigator is the product | Simple agents now beat hand-built ones: 65-77% against 16-53% on the same 90 cases ([2610.35767](https://arxiv.org/abs/2610.35767)) | [0009](../../adr/0009-prove-by-breaking-a-copy.md) |
| 2 | **Any investigator can plug in.** HolmesGPT is the one that ships; a bare loop, Claude Code and our own board are the others | Only our own board on HolmesGPT | The proof has to help *whoever* is asking, or it is worth little | [0012](../../adr/0012-any-investigator.md) |
| 3 | **Every fix is really tried on every recorded incident**, useless and harmful ones too | Try one fix, keep it if it works | Nobody seems to have published this from real copies. It says what the *best* fix was and what a bad one does | [0010](../../adr/0010-every-fix-tried.md) |
| 4 | **How we break things is hidden from the agent.** Faults arrive as real changes and real trouble, with plain names | Flags called `paymentFailure`, which the agent could read | The answer was lying in the room. ITBench dropped such faults for the same reason | [0011](../../adr/0011-hide-how-we-break-things.md) |
| 5 | **The exam has 30 kinds of fault nobody tuned on**, sealed before the work is finished | 4 kinds | With 4 kinds no result could ever count as proven. With 30 a real 20-point gain shows 86% of the time (simulated) | [0013](../../adr/0013-an-exam-that-can-decide.md) |
| 6 | **We measure the proof itself:** how often it passes a wrong cause, how often it fails the right one. Rivals may stay silent as often as Pager does; the exam breaks things by other means than the proof uses | Assumed it works | Others reproduce bugs to confirm them; we found nobody who says how often that misleads | 0009, 0013 |
| 7 | **The outage on the site is recorded, and says so.** The questions, the comparison and every experiment result behind it are real | A live cluster anyone can break | No free host is big enough to keep one running | [0014](../../adr/0014-recorded-outage-live-questions.md) |
| 8 | **The main model of the exam is an open one on Kaggle.** Stronger ones check that the ranking holds | Free frontier quotas for everything | The old plan needed about 96 million tokens; the free quota gives 200,000 a day per model | 0013 |
| 9 | **Own repository, HolmesGPT as a pinned library.** A separate real fork only for sending fixes back | (same) | Work in a fork isn't counted on your GitHub profile, and "forked from" hides who did what | [0001](../../adr/0001-build-on-holmesgpt.md) |
| 10 | **Merged pull requests are a bonus, never a gate** | At least 3 merged by 3 Feb | Of 76 pull requests from outside in the last 60 days, none was merged | [UPSTREAM](UPSTREAM.md) |
| 11 | **Nobody else is needed.** Checks by fresh agents, never called people | Chandan labels 60 explanations | Chandan's rule of 29 Dec for every project | |
| 12 | **The railway look is gone.** The look is chosen by Chandan from three moving worlds | "The signal box" | [DESIGN](DESIGN.md) says why | |
| 13 | **The repository goes public when step 2 starts** (Chandan, 30 Dec) | Private until launch | The free 16 GB machines are for public repositories only | |
| 14 | **Open source, Apache License 2.0** (Chandan, 31 Dec) | All rights reserved | Whoever lets Pager near a live system will want to read it and run it first. HolmesGPT and the shop have the same licence. The fonts keep their own | [NOTICE](../../NOTICE) |
| 15 | **The Yes lives outside Pager**, in a protected environment of GitHub that only its reviewer can approve. It carries the fingerprint of one plan; the shop checks it again before anything is touched | An approval button in our own code | Then no model, no job and no bug of ours can say yes. The price: it takes GitHub to answer | [LIVE](../proof/LIVE.md) (1 Jan 2027) |
| 16 | **The machines of a live run talk through git**, one reference each, and nothing else | A server or a message queue | Nothing to pay for or keep running, every word stays readable afterwards, and no machine can reach another | (1 Jan 2027) |
| 17 | **Of the fixes that heal, Pager asks for the one that costs customers least, then for the one that takes the cause away, then for the fastest** | The fastest | A way round that heals a minute sooner leaves the cause in the shop, and it comes back (F-0009) | [LIVE](../proof/LIVE.md) (1 Jan 2027) |
| 18 | **One look for every screen** (Chandan, 1 Jan 2027) | Three to choose from | Chandan played with them and settled it. It is shown when they say so | |
| 19 | **Which open model investigates is settled by marks written down first:** 95 in 100 valid tool calls or it is out; then the one that is right most often; then the faster one | The newest, or the one with the best public scores | Public scores say nothing about our shop and our tools | [AFFORD](../proof/AFFORD.md) (1 Jan 2027) |

**Words that changed.** What older pages call a *siding* is now **the copy**. *Siding gate* is **the fix test**. *Main line* is **production**.

## The three levels of "proven"

A match on the copy doesn't always prove the same thing, so Pager says which one it has:

1. **This change did it.** The real change from the history was put on a copy from before it, and the copy failed the same way.
2. **This kind of trouble, here.** For example "the link from checkout to payment is dropping packets". Recreated, not found in a change log.
3. **Here, but not why.** Making this service fail explains everything we see. What is wrong inside it stays open.

And three ways to stop short: **not proven** (it was tried, the copy failed differently) · **can't be tried** (nothing on a copy can stand in for it) ·
**can't tell** (two causes look the same from here; this is the one check that would separate them).

## What stays from the first plan

Nothing was cut. Every feature in the [PRD](PRD.md) keeps its number and has a place in the [plan](PLAN.md). The hypothesis board, the sub-agents, the signal
models, memory, the small model, Temporal, approvals, MCP, A2A and the rest now come after the proof works, and each has to show what it adds.

## Still open

| Question | Who, when |
|---|---|
| The name. "Pager" stays until then. PagerDuty launched an SRE agent called **Paige** in November 2026, and others hold the word for software. Suggestion: **Twice** (nothing in this field found in one search; check domains, npm, PyPI and trademarks first) | Chandan |
