# Does the recording answer like the shop did?

**Written 31 Dec 2026, before the counted run.** Step 3 of the [plan](../product/PLAN.md). An investigator, and later a visitor, asks a recorded outage questions. The answers must be the ones the living shop would have given.

## How it is played

One folder holds the outage: metrics, logs, traces, and every key of the cluster's own database except secrets. On a machine **without Docker**, Prometheus, Loki, Tempo, etcd and a real Kubernetes API server start from it as plain programs, in the versions that recorded it ([`play.py`](../../packages/pager-replay/pager_replay/play.py)).

- **What time is it?** The end of the recording. A question without a time gets that one ([`front.py`](../../packages/pager-replay/pager_replay/front.py)). `kubectl` and the API server write "5m ago" by the clock on the wall, so we build both with a clock that stands still at that second. Kubernetes itself isn't changed, only `time.Now` in the copy of Go that builds it ([`clock/`](../../packages/pager-replay/clock)).
- **Nothing can be changed.** The reader's key can't write and can't see secrets. This is tried at every start, and it doesn't start if one attempt gets through.
- **What isn't there:** `kubectl logs`, `exec` and `top` (there is no machine behind the recording). Logs come from Loki.

## The questions

580, made by fixed templates and a fixed seed from what the shop has: numbers, logs, traces, and the cluster through `kubectl`, in the mix of tools HolmesGPT has ([`ask.py`](../../packages/pager-replay/pager_replay/ask.py)). Nobody picks them.

The living shop is asked everything **twice**. Where it doesn't give the same answer itself, no recording can be right: such a question doesn't count, and we say how many there were. The first 500 that count, in a fixed shuffled order, make the score.

## The same means

- **Numbers:** the same series at the same moments, each number within 1%.
- **Logs:** the same lines, labels and moments. Only when an answer was cut off at its limit may the last moment be cut elsewhere.
- **Traces:** the same traces, and inside a trace the same spans.
- **The cluster:** the same words. An age may differ by the time that passed between question and recording. One internal counter (`resourceVersion`) is left out.

**The mark: 475 of 500 (95%)**, and also 95% of those whose answer isn't simply "nothing". The full rules are in [`same.py`](../../packages/pager-replay/pager_replay/same.py).

## The runs

Rehearsals on `recommendation-memory` until the machinery works; they don't count. Then **one counted run on `payment-release`**, a new machine and another seed. Whatever it says goes below.

## Results

None yet.
