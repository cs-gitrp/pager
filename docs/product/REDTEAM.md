# Pager: the case against it

**30 Dec 2026.** Written before building, so that the hardest questions come from us first. Two fresh agents looked for prior work and read HolmesGPT's code
(commit `0df5364`); the sums are ours ([bars.py](../proof/bars.py), [proof_bars.py](../proof/proof_bars.py)) and are simulated.

## 1. What could really kill it

| Rank | Killer | Why | Cheapest test | If it comes true |
|---|---|---|---|---|
| **1** | **A copy doesn't fail the same way twice.** Small copies lack real load. A study of 8 database incidents found deadlocks that "only emerged under the production cluster's concurrent load" ([2611.17304](https://arxiv.org/abs/2611.17304)) | Then there is nothing to compare, and no product | Plan step 2: the same fault on fresh copies must look more alike than two different faults. Before any other building | Compare more coarsely (which services, in what order). If that fails too, Pager becomes "every fix, really tried", which needs only *recovered or not* |
| **2** | **Different causes look the same.** Then the test passes wrong suspects, and "proven" is a lie with a stamp on it | In our simulation it helps clearly if it passes 1 wrong cause in 20 and fails 3 right ones in 20. At twice that, much of the gain could be had by simply staying silent. At 2 in 10 and 3 in 10 the right answers drop below having no Pager at all | Every incident is also tested with three *wrong* suspects, chosen to be tempting. No AI needed | Say *can't tell*, and name the check that separates them. A map of which causes can't be told apart is worth publishing by itself |
| **3** | **Agents get so good that nobody needs proof** | On ORCA-bench's public tasks a vendor reports about 80% in December, up from 25% in the July paper. Against an investigator that is right 75% of the time, the gain is fewer wrong answers, no longer more right ones | Run it with the strongest agent we have, not only a weak one | Being wrong 1 time in 5 on a production system is still too often. The fix test and the record remain |

## 2. "You didn't invent this"

| The attack | What is true in it | Our answer |
|---|---|---|
| **"Reproducing a bug to confirm it is old."** | Yes. Engineers do it daily; [Anduril](https://web.eecs.umich.edu/~ryanph/paper/anduril-sosp24-preprint.pdf) (2024) finds the fault that reproduces a failure; [HockeyStack](https://www.hockeystack.com/applied-ai/we-built-a-production-debugging-agent-that-finds-the-right-root-cause-92-4-of-the-time) reproduces code errors in a sandbox and compares the error, and tests the patch | We credit them. Ours compares how a *whole system* fails, for any investigator, and publishes how often the test is wrong. HockeyStack doesn't state that number |
| **"Testing fixes in a sandbox is old too."** | [GuardedAct](https://arxiv.org/abs/2609.11264), [STRATUS](https://arxiv.org/abs/2506.02009) (undo and retry), NeuBird, digital-twin-sre | We try *every* fix on *every* incident, harmful ones included, on real copies. The nearest, [Bondaruk 2026](https://link.springer.com/article/10.1186/s13677-026-01037-7), has 109,800 outcomes, all simulated |
| **"It's just HolmesGPT."** | It has sub-agent experiments, approved kubectl fixes, about 300 test cases that mostly run live, memory of skills. Its team tried a hypothesis tool and dropped it: it didn't reliably help | We don't claim any of those. HolmesGPT runs untouched, with and without Pager, on the same incidents. The difference is our work, and it is a number |
| **"Then HolmesGPT is only your connector library."** | For the board, yes. As the investigator that ships, no | The exam's main line is *stock* HolmesGPT + Pager. Nothing about it is rewritten |
| **"Other benchmarks exist on this very shop."** | At least five | Ours differs in three checkable ways: plain names, 30 sealed kinds of fault, every fix tried. We also run on theirs |

**Never say** "first", "only" or "nobody does this". Say "we looked and didn't find it", with the date.

## 3. "Your numbers mean nothing"

| The attack | What is true in it | Our answer |
|---|---|---|
| **"The answer is in the room."** | It was: 26 of 31 faults in the old list came from the demo's named flags or from Chaos Mesh. In ORCA-bench the traces themselves carry `productCatalogFailure` | Rebuilt (ADR 0011). A **cheater** that reads only names, flags and change times must do no better than guessing, or the incidents aren't used. We also publish what the leak is *worth*, by running both versions |
| **"The proof is circular: you cause the fault, then cause it again."** | It was: the old plan replayed the *known* cause | Pager may only try **its own suspicion**, and never learns the truth. Wrong suspicions are tested on purpose, and counted. And the sealed troubles are made by *other means* than the experiments, with both reported apart |
| **"You just gave it more tries."** | A fair worry. More thinking alone also helps | The same budget spent on voting is one of the examinees |
| **"It only looks good because it may say *can't tell*."** | The sharpest one, found by a fresh reader. Any device that keeps quiet states fewer wrong causes | Every rival may be silent **exactly as often**, on the cases it is least sure of (P5, P6). Pager has to win there |
| **"It just undoes changes one by one."** | For outages made by a change, partly | "Every recent change tried on a copy, no AI" sits in the exam too, and change-made and other outages are reported apart |
| **"The model has read about this shop."** | Likely; it is a famous demo | A renamed twin: same system, other names, shops and products. We publish the gap |
| **"Injected faults aren't outages."** | True, and it stays true | The sealed kinds copy the *shape* of real published outages, each with its source. We claim what was measured, nothing about your company |
| **"You wrote the exam and sat it."** | One person's project, so yes | A fresh agent session writes the sealed kinds from public write-ups; the lock's fingerprint is committed before the work ends; the key opens it once. Then public benchmarks written by others |
| **"Zero unsafe actions is luck."** | Zero in 50 only means below 5.8% | At least 700 attempts, attacks included, and the page shows the upper limit (0.53%), not the zero |

## 4. "Who would want this?"

| The attack | What is true in it | Our answer |
|---|---|---|
| **"It takes minutes; I need the site back now."** | Right. First stop the bleeding | Pager works beside the first rollback, and catches the case that hurts: the rollback that didn't help because the cause was elsewhere. The clock is on the screen |
| **"No company can copy its whole system."** | Many can't. Data, third parties and size get in the way | Copy the part that failed, with fake data and mirrored load. What can't be copied says *can't be tried*. We measure how often that is |
| **"A student can't build this."** | Not everything at once | Phase 1 is one incident, proven end to end. Each phase stands alone |
| **"It is a plan."** | Today, completely | Nothing is claimed as built |

## 5. What the first plan got wrong (24 Dec, ours)

| Claim | Truth |
|---|---|
| "HolmesGPT's evals use mocked tool output" | False today: they run live by default. The easiest sentence to knock down, and it is gone |
| "HolmesGPT lacks verified, approved fixes" | It has approved, allow-listed fixes. It lacks undo, a dry run and a test on a copy (none found in code or docs) |
| "Agents score 25%" | July's number. Now much higher on the public part |
| Calibration error of 0.08 or less, with 80 incidents | A *perfect* agent would pass 2% of the time |
| "Conformal risk control keeps errors among kept answers under 10%" | It doesn't promise that, and nothing does for unseen kinds of fault |
| 11 upstream issues waiting for us | 10 of them already have someone's pull request |
