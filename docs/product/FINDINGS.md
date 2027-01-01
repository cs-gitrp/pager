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

### F-0011 · 1 Jan 2027 · The first run with no hand in between had the right cause and didn't dare to say so
- **What happened:** [run 53128196302](https://github.com/cs-gitrp/pager/actions/runs/53128196302), a bad release of card payments. Two copies broken by that very release were 0.523 and 0.509 from the real shop; *same* was 0.45 or less. Pager stopped with "nearly, but not enough" and asked nothing ([LIVE](../proof/LIVE.md#runs)).
- **Expected:** this cause to be proven. On step 2's runs the same release had missed the mark in 4 of 6 tries, so the warning was there.
- **Why:** checked: accounts and order emails lost a third of their calls in the shop and in both copies. In the shop that stayed just inside its bumpy normal, and the rule counted "just inside" as the opposite of "just outside".
- **What changed:** such a sign now counts by how much of the movement the other side showed, and the marks are stricter: 0.36 instead of 0.45. Changed after seeing the run, so it says nothing about that run, and counts from the next. On step 2's runs the same fault is now always closer than another one, the hard pair left out.
- **Pass bar affected:** none of step 2's, which keeps its own rule and its 0.958. The live marks are first versions; the exam's are frozen at step 17.

### F-0012 · 1 Jan 2027 · The investigator blamed a database the shop doesn't have
- **What happened:** the same run. gpt-oss-20b, through HolmesGPT, asked six questions, two of them failed, and then accused "orders-db" and its rollout "at 11:14 UTC", quoting logs and traces. It had opened no log and no trace. This shop has no orders-db. It was sure of itself (`"unsure": false`).
- **Expected:** a weak model to be wrong, as in F-0010, but about parts that exist.
- **Why:** likely: it fills in the story it has read most often. The one thing it had right, a rollout at 11:14, it could read from the alert's time.
- **What changed:** Pager now says so in plain words next to the suspect, and tries the changes it sees for itself without waiting for the model. Later: compare every quoted piece of evidence with what was really opened.
- **Pass bar affected:** none. One run, one small model.

### F-0013 · 1 Jan 2027 · Proven can still be false where two troubles look the same
- **What happened:** with the new rule, on step 2's runs: if the quote service has one trouble and only its *other* one is suspected, Pager calls the wrong one proven, 36 times of 36 ([test](../../packages/pager-oncall/tests/test_oncall.py)). The old rule did it 34 times of 36.
- **Expected:** we knew the pair looks alike, and had written *can't tell*. That only holds if both are suspected.
- **Why:** checked: both faults stop the same orders in the same way.
- **Mended the same day:** the accused part itself now has to fail the same way. How many of its calls are slow tells the two apart in every minute of all six runs ([LIVE](../proof/LIVE.md#the-second-question-from-run-3-on)). My first guess, its processor use, did not: both use less.
- **What changed before that:** the question says when no other trouble in the same part was tried. The map of look-alikes is plan step 23. In this shop's six outages it needs the investigator to name the wrong one: a harmless release, put on a copy, changes nothing.
- **Pass bar affected:** none yet; it is the number EVALS P3 will judge.
- **The mending didn't hold, the same day:** on four fresh recordings it stayed silent 9 times of 36 where it should have named the cause, always for the starved service. It never named a wrong one (12 separate questions; we first wrote 36, having asked each three times). Why, and what comes next: [LIVE](../proof/LIVE.md#the-second-question-from-run-3-on).
- **Nor did the next one, quite:** on nine more recordings, predicted before they were made, it was right 72 times of 72 at the strength it was made for, and once in nine questions called a badly starved service a bad release ([LIVE](../proof/LIVE.md#the-fourth-version-and-its-prediction)). How a part's calls go says that it is slow, not why. We stopped sharpening that question and asked another: what does the part wait for?
- **That one held:** on twenty more recordings, predicted before they were made, right 36 times of 36, silent whenever the true trouble wasn't suspected (60 of 60), and never a wrong cause at other strengths (48 questions, 18 of them unanswered). These are 20 separate troubles of six kinds we made ourselves, so up to one wrong in seven is still possible ([LIVE](../proof/LIVE.md#the-fifth-version-and-its-prediction)).

### F-0014 · 1 Jan 2027 · With the calendar frozen, no timeout ever ran out
- **What happened:** HolmesGPT works on a recording with the date held still at the recording's end. The library we used for that (time-machine 2.19) also holds the stopwatch that timeouts are measured with. A free rehearsal on Kaggle showed it: with our new limit in minutes, both investigations stopped before their first question, "1,798,723,664 seconds used".
- **Expected:** only the date to stand still. A comment in our code said so, and nobody had tested it.
- **Why:** checked: inside the frozen clock, a wait of half a second had not ended after three.
- **What it could have done:** let one stuck tool hang an investigation for as long as the machine lives. It also made every "seconds" in our earlier evidence files 0. It didn't change what the model saw or answered.
- **What changed:** time-machine 3.6, which leaves the stopwatch alone, and a test that waits inside the frozen clock.
- **Pass bar affected:** none.

### F-0015 · 1 Jan 2027 · The investigator quoted a log line, with its time, and had never opened a log
- **What happened:** [live run 53137263887](https://github.com/cs-gitrp/pager/actions/runs/53137263887), a bad release of card payments. HolmesGPT with gpt-oss-20b named three causes, all of them a database whose connections are used up, and was sure (`"unsure": false`). It quoted this as found in checkout's logs: `2027-01-01T12:39:12Z ERROR db: connection pool exhausted, request timed out`.
  It had asked five questions. Two numbers came back as errors, the other three answers were empty. None was for a log or a trace, and checkout has no database.
- **Expected:** after F-0010 and F-0012, a wrong answer; not evidence made up to the second.
- **Why:** likely: with nothing in hand it wrote what such a report usually says.
- **Part of this is our fault:** one of the three empty answers was a crash. HolmesGPT holds each tool to 800 MB unless told otherwise, and our kubectl ran into that limit. It happened in 2 of the 12 cluster questions we have on file.
- **What Pager did with it:** it had the right cause from the cluster's own history 28 minutes earlier, proven on a copy. It still tried the investigator's idea: a copy with a slow database, 0 of 10 signs the same. It asked about the release.
- **What changed:** tools may use 2,000 MB now, as HolmesGPT's manual advises for such cases, and crashed tools are counted beside the model's own mistakes. This run was judged before that.
- **Pass bar affected:** none. One run, one small model on a slow machine; it says little about HolmesGPT with a strong one.

### F-0016 · 1 Jan 2027 · The one gate had holes, and a fresh reader found them
- **What happened:** after the second live run, an agent that hadn't written the engine read it, to make it do harm. It found ten ways. The worst: a run pressed again on GitHub gets a new shop, but hears the old plan and the old Yes, and would have obeyed both; a copy whose trouble crept in late was compared on its first two minutes, and there two different troubles look the same (0.352, under our mark of 0.36); a fix that went in but never came up was left in the shop, and the page said there was nothing to put back; a single machine that died without a word could keep Pager waiting for ever.
- **Expected:** that our own 41 tests and two live runs would have shown such things. They only tested what we had thought of.
- **Why:** checked: each was replayed without machines and did what the reviewer said. A Yes was tied to the run and to the words of the plan, not to the shop.
- **What changed:** each shop makes up a word for itself that is part of every fingerprint, and a run can't be played twice; fewer than six minutes of trouble never count; the way back is worked out before anything is touched, and names the exact version; every wait has an end. Each has a test that fails on the old code. One thing is open: the recording of the demo shop is a public download, settings and logs included. Fine for a demo, never for a real shop.
- **Pass bar affected:** none. As far as we can see, none of the ten changed what either live run said.
- **Follow-up, the same evening:** a second fresh reader checked the mending and found eight more, most of them older than it. Two mattered: with the cause proven and the undo healed, one suspect left without a copy kept Pager from ever asking (29 of 250 made-up nights); and a copy that couldn't be broken counted as *healed by the fix*. All eight are closed. Their simulator of whole nights, with copies that come late, never come, die, hang or can't be broken, is now one of our own tests: 200 nights, every one ended in time and no question was wrong. It only knows the failures we thought of.
