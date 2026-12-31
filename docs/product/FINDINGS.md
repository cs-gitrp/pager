# Pager: Findings ledger

One entry per surprise, failure, missed bar or deviation from the plan. Entries are
never edited after the fact except to add a dated follow-up. DEFENSE.md §5 draws from here.

## Entry format

```markdown
### F-0001 · 24 Dec 2026 · <short title>
- **What happened:** facts, with numbers and the result file or log link
- **Expected:** what the plan or a pass bar said
- **Why (best explanation):** and how sure (checked / likely / guess)
- **What changed:** code, design, or "claim dropped"
- **Pass bar affected:** PB# or none; bars are never moved, only reported
- **Follow-up:** dated notes appended below
```

## Things to watch for first (from the plan, not results)

- Whether the same fault fails the same way on two copies (plan step 2). The project stands on it.
- Whether shop and monitoring fit 16 GB of memory and 14 GB of disk.
- How often a fault moves nothing a customer would notice, per kind.
- What an investigation costs on the open model, in tokens and GPU minutes.
- Whether a recording answers like the live system.

## Entries

### F-0001 · 31 Dec 2026 · Half the minutes would have been blank
- **What happened:** in the first trial, half of the per-minute tables came back empty. The question to Prometheus started at a rounded second and the answers were cut to another one, so whether a run had numbers depended on the half second in which its fault went in.
- **Expected:** every minute filled.
- **Why:** checked: the same recording, asked again with whole seconds, is complete.
- **What changed:** the moment of the fault is a whole second, and a run whose window is empty now stops with an error instead of saving blanks.
- **Pass bar affected:** none. Found before any counted run; it would have spoiled about half of the 21.

### F-0002 · 31 Dec 2026 · The log store ran, said it was ready, and kept nothing
- **What happened:** Loki took no lines at all in trial 1: 20,349 refused, none kept. Nothing else complained.
- **Expected:** logs beside metrics and traces.
- **Why:** its log said "Ingester is shutting down", and its manual (3.7.11) says it stops taking logs when the disk is 90% full. The small free runner is likely that full once the shop's images are on it.
- **What changed:** that limit is off, unused tools are deleted from the runner first, and a run refuses to start until one order, its logs and its traces have all really arrived.
- **Pass bar affected:** none.

### F-0003 · 31 Dec 2026 · Two of the six faults did not bite
- **What happened:** recommendation lived happily with 170 MB, and quote with 15 thousandths of a processor was hardly slower: on a machine with time to spare, both limits have room.
- **Expected:** both to hurt.
- **Why:** likely: the shop gets about 20 orders a minute, far below what either part can do.
- **What changed:** strengths are set by trial, on runs that never count. The marks stay.
- **Pass bar affected:** none.

### F-0004 · 31 Dec 2026 · Our first test of step 2 could have passed without proving anything
- **What happened:** a fresh agent, asked to break the test before it ran, found eight holes. The worst: with 14 of 21 runs and one fault missing it still said "passed"; two failures that show nothing counted as the same.
- **Expected:** a test that can only be passed by the thing it tests.
- **Why:** checked, each one reproduced or read in the code. The same person wrote the test and hoped for its answer.
- **What changed:** the list is in [REPEAT.md](../proof/REPEAT.md#before-it-counted). The marks are the same.
- **Pass bar affected:** none moved. From now on every judge is attacked by a fresh agent before it judges.

### F-0005 · 31 Dec 2026 · A starved service says it is fine
- **What happened:** in the rehearsal, quote got too little processor. Three of four of its answers took under 2 ms by its own measure, while shipping waited 6 to 8 seconds for them and orders failed.
- **Expected:** quote itself looks slow.
- **Why:** checked: it handles one request at a time, and the queue forms before its clock starts.
- **What changed:** where the fault must show is the caller. For the proof later: the service that looks innocent can be the cause, and its caller the first to complain.
- **Pass bar affected:** none.

### F-0006 · 31 Dec 2026 · The same fault does fail the same way twice, but knowing the names is nearly as good
- **What happened:** step 2 passed: 0.958 against a mark of 0.90, best of 10,000 shuffles 0.807, copies left alone without a stray sign. Two troubles in one service: 0.796, missed. Comparing only *which* parts moved gives 0.905 ([results](../../results/step2/repeat.json)).
- **Expected:** a pass, and a miss on the hard pair. We had written both down before.
- **Why:** checked: 78 of the 102 lost comparisons are the two quote faults, which stop the same orders; one sign of about sixteen tells them apart and weighs no more than the rest.
- **What changed:** nothing in the test. Pager says *can't tell* between those two until a better pattern passes on new copies. No claim is made for the finer measure from the whole score.
- **Pass bar affected:** none moved. Step 2's three marks passed; the hard pair missed its own.

### F-0007 · 31 Dec 2026 · Our order of events is nearly empty
- **What happened:** 144 of 172 signs begin in the first minute after the fault. *Who went first* can't be read at one-minute steps.
- **Expected:** a visible chain, from the cause outwards.
- **Why:** checked: a shop this small passes a fault on within seconds.
- **What changed:** nothing yet. The recordings hold 15-second readings and every trace, so the order can be measured finer. Until then no page may say that the order proved anything.
- **Pass bar affected:** none.

### F-0008 · 31 Dec 2026 · The fix everybody reaches for made both outages worse
- **What happened:** 16 fixes were really tried on 16 broken shops ([FIXES](../proof/FIXES.md#results)). Restarting the whole shop left a checkout taking 3 s after one outage and 10 s after the other, with no sign of recovery in the ten minutes recorded.
- **Expected:** we had written down that it would heal both.
- **Why:** checked: a bug in the shop's own checkout (3.2.0). Any waiting order takes any confirmation from Kafka, so a few lost in the restart keep everyone waiting for good. Predicted: the number waiting never touches zero again. Found: it stays at 2 and at 7 for nine minutes; without a restart it touches 0 every minute ([numbers](../../results/fixes/waiting.json)). Fixed by its makers on 29 Dec, after our version.
- **What changed:** nothing in the shop: a trap we didn't build is worth more than one we did. The screens show it as recorded.
- **Pass bar affected:** none.

### F-0009 · 31 Dec 2026 · Our blocked line is washed away by almost anything
- **What happened:** five of eight fixes heal it, the wrong ones too: undoing an innocent release, restarting checkout, giving it more memory, running twice the payment services.
- **Expected:** mostly this. We had written it down.
- **Why:** checked in the code: the block names two addresses, and a restarted part gets a new one.
- **What changed:** faults for the exam (steps 14, 15, 18) must hold through a restart where the real thing would, and the choice between fixes that all heal needs a second question: does it take away the cause?
- **Pass bar affected:** none.

### F-0010 · 31 Dec 2026 · The first investigation named a cause its own evidence never mentions
- **What happened:** HolmesGPT 0.50.0, unchanged, behind our gate, asked a recorded outage with a small open model (gpt-oss-20b on a free machine: 11 questions, 48 minutes). Suggestions had run out of memory. It answered *checkout*, without a doubt (`"unsure": false`), "because every trace has a checkout span with an error" ([answer](../../results/holmes/first-gpt-oss-20b.json)).
- **Expected:** a weak model to be unsure, or slow.
- **Why:** checked in the evidence file: the one trace search it leans on holds the word *checkout* 0 times and *recommendation* 10 times, once for each trace. The model made the reason up; the tools and the gate gave it the right data.
- **What changed:** nothing in HolmesGPT, and this says little about it with a strong model. It is one run on one incident with a small one. But it is what Pager exists for: a sure answer isn't a proof. The second model (Qwen3.5-9B) gave no answer at all: 30 questions, 11 of them badly written, and then it ran into our limit of 600,000 tokens.
- **Pass bar affected:** none. Step 5 chooses the model, and counts badly written questions.
