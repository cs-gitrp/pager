# Eight fixes, each really tried

**Written 31 Dec 2026, before the first run.** A first look ahead at plan step 11 and [ADR 0010](../../adr/): the incident screens show eight fixes for two outages, and seven of the eight were made up. This replaces them with recordings.

## What is run

The two outages of [step 2](REPEAT.md) that the screens use, `database-slow` and `payment-link`, broken the same way and at the same strength. One fresh machine per fix: 4 minutes to warm up, 10 calm, the fault, 4 minutes of trouble, then one fix, then 10 minutes to see what it does. 16 machines, one run each: enough for a picture of what happened, **not enough for a claim about how often a fix works.**

The fixes are what an engineer on call would think of; the list is in [`fixes.py`](../../packages/pager-bench/pager_bench/fixes.py).

## How a fix is judged

Where customers are: failures and slowness at the front door, the shop pages and checkout ([`fixed.py`](../../packages/pager-proof/pager_proof/fixed.py)).

- **Healed:** in the last three minutes none of these is away from its own calm level, by the rule of step 2.
- **Worse:** not healed, and something is clearly worse than just before the fix: 10 more failures in 100 calls, or twice as slow. A shop nobody can call at all counts as worse.
- **Better, not well** (added after the first runs, see the end): not healed, nothing clearly worse, something clearly better.
- **No change:** anything else.
- Beside it: how many minutes until it was well for good, and what the fix cost on the way.

## What we expect

| | We expect to heal | We expect to do nothing |
|---|---|---|
| Slow database | Putting the settings back. **Also restarting the database, and with it the whole shop:** we slow its network from outside, and a fresh one starts without that | Restarting products or checkout, twice the products, more memory for products |
| Blocked line | Opening the line. **Also anything that gives checkout or payment a new address,** because we block the two addresses: undoing the release, restarting checkout, more memory for checkout, restarting everything | Restarting the order queue. Twice the payment services: perhaps half |

If that comes true, it says something about our bench as well: a fault that any restart washes away is too easy, and a wrong fix can look right. The kinds of fault for the exam (steps 14, 15 and 18) must survive a restart where the real ones do.

## Results

**31 Dec 2026**, [the 16 runs](https://github.com/cs-gitrp/pager/actions/runs/52960761620), [`results/fixes/fixes.json`](../../results/fixes/fixes.json). One run per fix: this says what happened, not how often it would.

| Slow database | | Blocked line | |
|---|---|---|---|
| Put the settings back | **healed**, at once | Open the line | **healed**, after 1 minute |
| Restart the product database | **healed**, after 1 minute | Undo the last release of card payments | **healed**, after 1 minute |
| Restart products | no change | Restart checkout | **healed**, at once |
| Twice the products | no change | Twice the payment services | **healed**, after 2 minutes |
| More memory for products | no change | More memory for checkout | **healed**, at once |
| Restart checkout | no change; for 2 minutes nobody could check out | Restart the order queue | no change |
| Do nothing | no change | Do nothing | no change |
| **Restart the whole shop** | **worse:** up to 57 of 100 calls failed for three minutes; a checkout then takes 3 s (before the fix 0.8 s, calm 0.03 s) | **Restart the whole shop** | **worse:** orders go through again, but a checkout takes 10 s and the slowest pages 3 s (before 0.02 s) |

(Times are the slowest one in twenty, or one in four where there are few calls, as in step 2.)

**Against what we expected:** 11 of the 14 expectations above came true. Two were wrong in the same place: we expected restarting the whole shop to heal both, and it made both worse. "Perhaps half" for twice the payment services was a full recovery.

**Why a full restart leaves checkout slow: a bug in the shop itself, not one of ours.** In version 3.2.0 every order waits for a word from Kafka, and any waiting order takes any word that comes. A few get lost while Kafka restarts, and from then on each order waits for a later one.
We predicted from this that the number of waiting orders never falls to zero again, and looked: it stays at **2** after one restart and at **7** after the other, for all nine minutes, and touches **0** every minute in two recordings without it ([`waiting.json`](../../results/fixes/waiting.json), [`waiting.py`](waiting.py)). Seven waiting at about one order a second is the 6.4 s we see. Its makers [fixed it on 29 Dec](https://github.com/open-telemetry/opentelemetry-demo/pull/4234), after the version we use.

**What it says about our bench:** five of eight fixes heal the blocked line, because it hangs on two addresses that any restart changes. Too easy: a wrong fix looks right. Faults for the exam must survive a restart where real ones do.

**The rule was mended afterwards.** The first one compared the speed of a part before and after a fix even if most of its calls had been failing before, and failing is quick. Such a comparison is now left out, and the costs and what is left are written down. No verdict changed ([what the first rule said](../../results/fixes/first-rule.json)).
