# Eight fixes, each really tried

**Written 31 Dec 2026, before the first run.** A first look ahead at plan step 11 and [ADR 0010](../../adr/): the incident screens show eight fixes for two outages, and seven of the eight were made up. This replaces them with recordings.

## What is run

The two outages of [step 2](REPEAT.md) that the screens use, `database-slow` and `payment-link`, broken the same way and at the same strength. One fresh machine per fix: 4 minutes to warm up, 10 calm, the fault, 4 minutes of trouble, then one fix, then 10 minutes to see what it does. 16 machines, one run each: enough for a picture of what happened, **not enough for a claim about how often a fix works.**

The fixes are what an engineer on call would think of; the list is in [`fixes.py`](../../packages/pager-bench/pager_bench/fixes.py).

## How a fix is judged

Where customers are: failures and slowness at the front door, the shop pages and checkout ([`fixed.py`](../../packages/pager-proof/pager_proof/fixed.py)).

- **Healed:** in the last three minutes none of these is away from its own calm level, by the rule of step 2.
- **Worse:** not healed, and something is clearly worse than just before the fix: 10 more failures in 100 calls, or twice as slow. A shop nobody can call at all counts as worse.
- **No change:** anything else.
- Beside it: how many minutes until it was well for good, and what the fix cost on the way.

## What we expect

| | We expect to heal | We expect to do nothing |
|---|---|---|
| Slow database | Putting the settings back. **Also restarting the database, and with it the whole shop:** we slow its network from outside, and a fresh one starts without that | Restarting products or checkout, twice the products, more memory for products |
| Blocked line | Opening the line. **Also anything that gives checkout or payment a new address,** because we block the two addresses: undoing the release, restarting checkout, more memory for checkout, restarting everything | Restarting the order queue. Twice the payment services: perhaps half |

If that comes true, it says something about our bench as well: a fault that any restart washes away is too easy, and a wrong fix can look right. The kinds of fault for the exam (steps 14, 15 and 18) must survive a restart where the real ones do.

## Results

None yet.
