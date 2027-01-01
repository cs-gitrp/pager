# Pager

**An AI on-call engineer that proves it's right before it touches anything.**

When something breaks, the alert wakes Pager. It investigates by itself, then breaks a healthy copy the same way to see if it was right. If the copy fails exactly like the real system, that was the
cause. If it doesn't, Pager was wrong and looks further. It tries the fixes on the copy, and comes to a person once, with the fix that worked. *Break it twice, fix it once.*

**Where it stands, 1 January 2027.** It runs, from the alert to the question, with nobody helping, on a demo shop and free machines. It isn't a product you can point at your own system yet.

- **Does the same fault fail the same way twice?** Yes, on 24 fresh copies, with the marks written down first: two copies with the same fault looked more alike than two with different faults in 95.8% of comparisons (mark 90%; with six faults the true value could lie between 88% and 100%). It missed on two troubles in
  the same service (79.6%), and just knowing *which* parts moved already gives 90.5%. [All of it](docs/proof/REPEAT.md#results)
- **Live, twice so far.** A sealed outage arrives in a running shop, the alert wakes Pager, and eleven copies are built to be broken. The first time it had the right cause and didn't dare to say so. The second time it proved a bad release on a copy and asked to undo it, while the free model behind it blamed a database
  and quoted a log line that it had never read. [Every run](docs/proof/LIVE.md#runs)
- **Where the method ends:** [LIMITS](docs/LIMITS.md). **What surprised us:** [FINDINGS](docs/product/FINDINGS.md).

## Run one yourself

Free, on GitHub's machines, about an hour. Fork this repository, open *Actions*, and start **On call** with an outage of your choice, or *surprise*. Before that, make an environment called `production` in your fork's settings with yourself as the required reviewer: that is the one who is asked *may I?*
Without it nobody can say yes, and the shop is left as it is. Nothing of yours is touched: the shop is built for the run and gone afterwards. The question shows its plan with the exact words to answer with. We haven't tried this from another account yet; if it fails for you, please [say so](https://github.com/cs-gitrp/pager/issues).

## Whose work is what

| Theirs, with thanks | Ours |
|---|---|
| [HolmesGPT](https://github.com/HolmesGPT/holmesgpt) (CNCF, Apache-2.0): the investigator Pager ships with, used as a library, never copied | Turning a suspicion into an experiment, running it on a copy, and comparing two failures |
| [OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) (Apache-2.0): the shop we break | The faults, the patched shop that gives nothing away, the sealed exam |
| Prometheus, Loki, Tempo, Kubernetes, Temporal, OPA | Every fix tried on every incident, and the gate that guards real changes |
| [RCAEval](https://github.com/phamquiluan/RCAEval), [ORCA-bench](https://github.com/ORCA-bench/ORCA-bench): other people's exams | The site, the small model, the write-up of what failed |

The question that decides whether ours is worth anything: *the same HolmesGPT, on the same incidents, with and without Pager.* See [EVALS](docs/product/EVALS.md).

## Where things are

| Read | For |
|---|---|
| [DECISIONS](docs/product/DECISIONS.md) | What it is and what was decided. **Wins over every other page** |
| [PLAN](docs/product/PLAN.md) | What to do next |
| [DESIGN](docs/product/DESIGN.md) | How it should feel, and how the look gets chosen |
| [LIMITS](docs/LIMITS.md), [REDTEAM](docs/product/REDTEAM.md) | Where it ends, and the case against it |
| [EVALS](docs/product/EVALS.md) | The exam and its pass marks |
| [PRD](docs/product/PRD.md), [TRD](docs/product/TRD.md), [DATA](docs/product/DATA.md) | Every feature, how each is built, every source and licence |
| [UPSTREAM](docs/product/UPSTREAM.md), [CONTRIBUTIONS](docs/CONTRIBUTIONS.md) | Giving back, and the ledger of whose work is whose |
| [adr/](adr/) | One page per decision |
| [docs/proof/](docs/proof/), [results/](results/) | The sums behind the plan, and what they gave |

## Licence

Open source under the [Apache License 2.0](LICENSE): read it, run it, change it, use it in your own work, and keep the notice. The fonts have licences of their own; see [NOTICE](NOTICE). HolmesGPT and the shop are not copied here.
