# Pager: what to do, in what order

**30 Dec 2026.** Steps, not days. A step is done when its proof passes and the result is written down here, with a tick. Read [DECISIONS](DECISIONS.md) first.
IDs in brackets are features of the [PRD](PRD.md). Nothing from the first plan was cut; the order changed: **the riskiest question first, then one incident proven end to end, then width.**

## 0. The unknowns (nothing else is worth building before step 2 passes)

- [x] **1. The shop runs.** Astronomy Shop, Prometheus, Loki, Tempo in a Codespace. *Proof:* it sells; memory, disk (runners have only 14 GB), start time and minutes per run written down.
  **Done 31 Dec 2026**, on GitHub's free 16 GB machines, over the 24 counted runs: it sells to 90 visitors; memory peaks at 4.5 to 5.1 GB; 10 GB of disk taken, 98 GB still free; recording starts 7 to 8 minutes after the machine does, 4 of them warming up; 30 to 34 minutes per run; one recording is 87 to 141 MB.
- [x] **2. Does it fail the same way twice?** *The question the project stands on.* Six faults: a buggy release, a blocked link, a memory limit too low, a slow database, and **two different troubles in one service** (the hard part). Each on 3 fresh copies, same strength, other
  traffic seed, plus 3 copies left alone: 21 runs. Measure: the simple first pattern in TRD §9.0. *Proof:* two copies with the same fault look more alike than two with different faults in at least 9 of 10 comparisons, more than shuffled labels ever reach; the ones left alone stay
  calm. Two rounds of improvement allowed. If it still fails, stop and follow REDTEAM §1, killer 1.
  **Passed 31 Dec 2026** ([REPEAT.md](../proof/REPEAT.md#results)): 0.958 against a mark of 0.90, best shuffle 0.807, copies left alone calm. **Missed:** the two troubles in one service (0.796), so there Pager says *can't tell* for now. Naming the parts that moved already gives 0.905, so nothing
  is claimed yet for the finer measure. 24 runs, not 21: three harmless releases were added as a control.
  *Where:* public GitHub machines (16 GB, free). **Chandan said yes to a public repository on 30 Dec 2026.** Make it public when this step starts: `private/` stays out, scan for secrets first.
- [x] **3. Record and play back** (B2). One incident in a folder; Prometheus, Loki and Tempo answer from it as plain programs, no Docker, and so does a **read-only Kubernetes** (`kube-apiserver` and `etcd` as plain programs, filled from the recording, with events and rollout
  history), because investigators ask it too. "Now" is always the end of the recording, set by our wrapper. *Proof:* 95% of 500 questions get the live answer: same lines and series, numbers within 1%.
  **Passed 31 Dec 2026** ([PLAYBACK.md](../proof/PLAYBACK.md#results)): 496 of 500 (99.2%) on a machine without Docker; numbers, logs and the cluster without a miss, traces 75 of 79.
- [x] **4. HolmesGPT behind our wrapper.** Its own loop, untouched, but every tool's answer passes through our code first (TRD §1). *Proof:* it answers the recorded incident, and it refuses to start if one tool isn't wrapped, `bash` and `internet` included.
  **Done 31 Dec 2026.** Every answer passes the gate, `bash` and `internet` are refused, one loose tool stops everything: [tests](../../packages/pager-holmes/tests/test_gate.py), run in Actions. It answered a recorded outage end to end, and **the answer was wrong**: a small open model named a cause its own evidence never mentions ([F-0010](FINDINGS.md)). Step 5 looks for a model that is good enough.
- [ ] **5. What can we afford?** Three open models on Kaggle (T4 x2), the best that fit on that day; start with Qwen3.5-9B and gpt-oss-20b. *Proof:* investigations per GPU hour, tokens each, valid tool calls (95% or more, or the model is out); one chosen; the whole exam's cost
  written down against 30 GPU hours a week, shared with other projects. Also: may Claude Code be an examinee under its terms, and how many a day (at most 3, one at a time, on Chandan's PC by day, while the recording plays on a GitHub machine; only if that can't work, as a script on a GitHub machine).
  **Begun 1 Jan 2027:** the rules and the three models are fixed before anything was measured: [AFFORD.md](../proof/AFFORD.md).
- [ ] **6. The look** (runs beside 1 to 5). DESIGN §5: study 30 or more references, then three moving worlds with one working product screen each. *Proof:* Chandan has played with all three and picked. The name too.

## 1. One incident, proven (the first thing to play with)

- [x] **7. One honest incident:** a release with a real bug, plain names, two innocent changes beside it.
  **Done 1 Jan 2027** ([run 2](../proof/LIVE.md#2-another-bad-release-of-card-payments-1-january-2027-proven-and-asked)): a bad release of card payments, a harmless one of shipping prices and a new memory limit beside it, sealed before the start.
- [ ] **8. From suspicion to experiment,** first version: put a change back, block or slow a link, lower a limit. *Proof:* each one bites on a healthy copy.
  **Nearly, 1 Jan 2027:** five kinds of experiment from a fixed list. A change, a blocked line, a slow store and a limit that is too low each bit. A slow line between two services, and a part that is down, are built and not tried yet.
- [x] **9. Comparing two failures,** first version, with a healthy copy beside it. *Proof:* on step 2's runs it says "same" and "different" correctly.
  **Done 1 Jan 2027, and still being sharpened:** every version, its prediction and what came out stand in [LIVE](../proof/LIVE.md#the-marks).
- [x] **10. The whole night in small.** An alert wakes Pager; HolmesGPT names suspects, Pager tries them. *Proof:* one wrong suspect refuted, the right one proven, **no hand in between from alert to verdict**, real clock shown.
  **Done 1 Jan 2027** ([run 2](../proof/LIVE.md#2-another-bad-release-of-card-payments-1-january-2027-proven-and-asked)): from the alert to the question without a hand, 62 minutes; the release proven on a copy, three other suspects refuted, one of them the investigator's.
- [x] **11. Six fixes on that incident,** one useless, one harmful. *Proof:* what each did is saved, and the run now ends by itself with one message: what broke, the proven cause, the fix that worked, *may I?*
  **Done 1 Jan 2027** ([run 2](../proof/LIVE.md#2-another-bad-release-of-card-payments-1-january-2027-proven-and-asked)): seven answers tried on copies: undoing the release healed it, restarting card payments made it worse, five changed nothing. One question at the end.
- [ ] **12. Play it** (D2, D3, D4). The opening and the incident screen in the chosen look, on this real recording. *Accuse* works for every suspect because each was really run. **Chandan plays. Don't go wide before they like it.**

## 2. The bench

- [ ] **13. A shop that gives nothing away:** plain flag names and messages, patched and built in Actions, credited. And its renamed twin.
- [ ] **14. Breaking things unseen** (B1, ADR 0011). *Proof:* from the agent's rights and data there is no trace of how it was done.
- [ ] **15. The 30 open kinds of fault** (B3, B9, B10): about 18 changes, 12 troubles from outside. *Proof:* each bites, its undo restores. Candidates for Kafka, Valkey and PostgreSQL: [KINDS](KINDS.md).
- [ ] **16. Recording in bulk.** 20 machines at once. Labels go into a separate locked file, never into the recording. Drop every trace that ended after "now" ([PLAYBACK](../proof/PLAYBACK.md#results)).
- [ ] **17. The cheater,** the plain rules and the known methods (M7, B4). *Proof:* the cheater does no better than guessing. Then simulate the open chances in EVALS §5 and **freeze the pass marks.**
- [ ] **18. The sealed 30,** by a fresh session (EVALS §2). *Proof:* fingerprint committed, key put away, each kind bites, and each has its true experiment and three wrong suspects, according to a yes/no report only.
- [ ] **19. Scoring and result files** (B7). *Proof:* hand-made answers get the right score. The page *Proof* (D5) reads them.

## 3. The proof, for real

- [ ] **20. All nine experiments** (TRD §9.0), with their strength fitted to what was seen.
- [ ] **21. The comparison, tuned** on the open incidents only.
- [ ] **22. Three tempting wrong suspects for every open incident.** *Proof:* it passes at most **1 in 20** of them and fails at most **3 in 20** true ones. At twice that, half the marks would be a coin toss (`results/plan-check/proof_bars.json`): stay here until it holds. Also the three ways of breaking, apart (EVALS §2).
- [ ] **23. "Can't tell":** the map of causes that look the same, and the one check that would separate each pair (V6).
- [ ] **24. The other examinees** (bare loop, Claude Code) and the controls (voting, answering only when sure, every recent change tried) on the open set. The nightly trickle for the second model starts, in GitHub Actions.
- [ ] **25. Faster:** suspects side by side, equal experiments run once. *Proof:* time per proof before and after.
- [ ] *Page:* the incident screen, finished: every state, both themes, phone.

## 4. Every fix, really tried

- [ ] **26. The list of fixes** (R1), each with its undo; rules (R2), rights (R6), dry run by default (R7).
- [ ] **27. All of them on all open incidents** (about 150 x 8 runs). *Proof:* the table is complete, failures of the machinery marked as such and run again.
- [ ] **28. Choosing.** Judged by the distance to the best real fix. *Page:* **Fix it yourself.**
- [ ] **29. On "production"** (a second copy that plays the real one): test (R3), ask (R4), apply in steps, watch, undo by itself (R5), the road for what can't be tested (R8). *Proof:* a forced failure is undone every time.

## 5. On call, by itself

The proof and the tested fix are what make it safe to let Pager work alone. From here on it is a product: nobody starts it, nobody watches it, and it stops at one question.

- [ ] **30. Alerts wake it** (I1), a storm of them becomes one incident (I2). **31. It survives a crash** halfway (Temporal). *Proof:* workers killed at every stage, no action takes effect twice. A bar is proposed in [KINDS](KINDS.md#part-2-proposed-bars-written-before-the-work).
- [ ] **32. It comes to you** (I3, I4, I5): Slack first, then PagerDuty and n8n. One message: what broke, what caused it and how that was proven, the fix that worked on the copy, one button. **33. Timeline and write-up** (D6, P1).
- [ ] *Proof of the whole:* **ten open incidents in one unattended night.** In the morning each is either solved up to the question, or says plainly where it stopped and why. *Page:* **Incidents.**

## 6. A better detective

- [ ] **34. Signals:** metrics (M3), log patterns (M4), suspicious changes (M6), each against its plain rule. **35.** Traces (M5), all methods joined (M7), alert groups (M8).
- [ ] **36. The board** (V1, V5, V7, V8, V10). **37.** Specialists in parallel, better starting guesses, more effort on hard ones (V2, V3, V4).
- [ ] **38. Memory** (K1, K2, K4). **39.** What each is worth: on and off, on the open set. What doesn't help is switched off and said so.

## 7. Safety

- [ ] **40. The reader behind glass** (S1), the split of powers (S2), private data (S3). *Proof:* no raw log text ever reaches the part that decides (checked on every saved request).
- [ ] **41. Attacks:** orders and advice (B8). **42.** The proof as a weapon: a copy has no way out. **43.** Red team on every release (S4), a log nobody can quietly edit (S5).
- [ ] *Page:* **Lie to it.**

## 8. The small model, with Distill

- [ ] **44. Learning material** from open incidents only. **45.** First training. **46.** Learning from outcomes: rewarded for a suspicion that was proven and a fix that worked (M1). **47.** When to hand over (M2).
- If it isn't ready, the exam goes ahead without it, and it is tested on other people's exams only. The seal is broken once.

## 9. The exam

- [ ] **48. Rehearsal** on open incidents, from start to page. **49. Open the seal.** Run everything in EVALS §4, all fixes on the sealed incidents included. **50.** Other people's exams (B5, B6), the leak's worth, the renamed twin.
- [ ] **51. Publish all of it,** misses included; read the wrong answers; fill in `private/DEFENSE.md`. *Page:* **Proof**, final. The data set of every fix tried goes to Hugging Face.

## 10. Open to everything else

- [ ] **52.** MCP, A2A, AG-UI, API and command line (X1-X4, I6). **53.** Shadow mode, lessons as pull requests (O4, K3). **54.** Pager watches itself, cost per incident, AI faults (O1, O2, V9). **55.** Storms and fifty at once (O3). A bar is proposed there too.
- [ ] *Page:* the machinery (D7).

## 11. Finish

- [ ] **56.** Helm, OpenTofu, GitOps, signed images. **57.** Security pass against TRD §18. **58.** *Built on*, *Models* (M9), the extra cards (D1, D8), browser agents (D9).
- [ ] **59.** One pass over every page by fresh agents. **60.** README, film, case study. **61.** `v1.0.0`.

## Alongside: giving back (U1)

A few hours a week at most, never in the way. [UPSTREAM](UPSTREAM.md) says what is worth doing now that most open issues are taken.

## Only Chandan can

1. Pick the world and the name (step 6), and play step 12.
2. Say yes to every public release (the public repository itself: agreed 30 Dec 2026).
3. Nothing for Claude Code as an examinee: agreed (1 Jan 2027), on the PC by day, at most 3 runs a day, if its terms allow it.
4. Create the free Slack and PagerDuty developer accounts (step 32).
5. Send upstream pull requests under their own name, able to explain each line.

## Every step

Tests pass · a result has its file · a screen was designed first and looked at in a real browser · anything that can change a system goes through the one gate and has a test that it is refused · what went
wrong goes into [FINDINGS](FINDINGS.md) · commit with a real date.
