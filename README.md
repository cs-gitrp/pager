# Pager

**An AI on-call engineer that proves it's right before it touches anything.**

When something breaks, the alert wakes Pager. It investigates by itself, then breaks a healthy copy the same way to see if it was right. If the copy fails exactly like the real system, that was the
cause. If it doesn't, Pager was wrong and looks further. It tries the fixes on the copy, and comes to a person once, with the fix that worked. *Break it twice, fix it once.*

> **31 Dec 2026: the first result, and no product yet.** The question it all stands on, *does the same fault fail the same way twice?*, was tested on 24 fresh copies of a shop, with the marks written down first. It passed: two copies with the same fault looked
> more alike than two with different faults in 95.8% of comparisons (mark: 90%). It missed on two different troubles in the same service (79.6%), and just knowing which parts moved gives 90.5%. [All of it](docs/proof/REPEAT.md#results).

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
| [REDTEAM](docs/product/REDTEAM.md) | The case against it |
| [EVALS](docs/product/EVALS.md) | The exam and its pass marks |
| [PRD](docs/product/PRD.md), [TRD](docs/product/TRD.md), [DATA](docs/product/DATA.md) | Every feature, how each is built, every source and licence |
| [UPSTREAM](docs/product/UPSTREAM.md), [CONTRIBUTIONS](docs/CONTRIBUTIONS.md) | Giving back, and the ledger of whose work is whose |
| [adr/](adr/) | One page per decision |
| [docs/proof/](docs/proof/), [results/](results/) | The sums behind the plan, and what they gave |

## Licence

Open source under the [Apache License 2.0](LICENSE): read it, run it, change it, use it in your own work, and keep the notice. The fonts have licences of their own; see [NOTICE](NOTICE). HolmesGPT and the shop are not copied here.
