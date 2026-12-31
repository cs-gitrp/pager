"""Plan step 2: does the same fault fail the same way twice?   python -m pager_proof.repeat RUNS_DIR OUT.json

Reads one folder per run (signals.json and label.json). The marks are in docs/proof/REPEAT.md and were written before the first run.
"""
from __future__ import annotations
import json
import random
import sys
from itertools import combinations
from pathlib import Path

from .pattern import pattern, distance, readable

MARK = 0.90
SHUFFLES = 10_000
CUSTOMER = ("frontend", "frontend-proxy", "checkout")     # where customers would notice
CALM_CELLS = 2                                # a copy left alone may have this many stray cells, none of them the customers'
NEAR = {"same service (quote)": ("quote-release", "quote-cpu"), "same victims (payment)": ("payment-release", "payment-link")}


def auc(same: list, other: list) -> float:
    """How often two copies of one fault are closer than two of different faults. A tie counts half."""
    wins = sum((s < o) + 0.5 * (s == o) for s in same for o in other)
    return wins / (len(same) * len(other))


def split(labels: list, gaps: dict, keep=None) -> tuple:
    same, other = [], []
    for i, j in combinations(range(len(labels)), 2):
        if keep and (labels[i] not in keep or labels[j] not in keep):
            continue
        (same if labels[i] == labels[j] else other).append(gaps[i, j])
    return same, other


def judge(runs: list, shuffles: int = SHUFFLES, seed: int = 2) -> dict:
    """runs: [(name, fault or 'none', pattern)]"""
    broken = [r for r in runs if r[1] != "none"]
    calm = [r for r in runs if r[1] == "none"]
    labels = [r[1] for r in broken]
    gaps = {(i, j): distance(broken[i][2], broken[j][2]) for i, j in combinations(range(len(broken)), 2)}
    score = auc(*split(labels, gaps))
    rng, best, reached = random.Random(seed), 0.0, 0
    for _ in range(shuffles):
        mixed = labels[:]
        rng.shuffle(mixed)
        if all(mixed[i] == mixed[j] for i, j in combinations(range(len(labels)), 2) if labels[i] == labels[j]):
            continue                          # the same grouping under other names is not a shuffle
        s = auc(*split(mixed, gaps))
        best, reached = max(best, s), reached + (s >= score)
    # How much does it hang on one run? Leave each out in turn.
    without = []
    for k in range(len(broken)):
        idx = [i for i in range(len(broken)) if i != k]
        sub = {(a, b): gaps[idx[a], idx[b]] for a, b in combinations(range(len(idx)), 2)}
        without.append(auc(*split([labels[i] for i in idx], sub)))
    near = {name: auc(*split(labels, gaps, keep)) for name, keep in NEAR.items() if all(labels.count(f) > 1 for f in keep)}
    quiet = {n: not any(s in CUSTOMER for s, _ in p) and len(p) <= CALM_CELLS for n, _, p in calm}
    bites = {n: any(s in CUSTOMER for s, _ in p) for n, _, p in broken}
    return {
        "score": score, "mark": MARK, "worst_without_one_run": min(without),
        "shuffled_best": best, "shuffled_reached": reached, "shuffles": shuffles,
        "near_pairs": near, "calm_ok": quiet, "customers_noticed": bites,
        "passed": score >= MARK and score > best and len(calm) > 0 and all(quiet.values()),
        "hard_pair_passed": near.get("same service (quote)", 0.0) >= MARK,
        "distances": [[broken[i][0], broken[j][0], round(g, 4)] for (i, j), g in gaps.items()],
        "patterns": {n: readable(p) for n, _, p in runs},
    }


def load(folder: Path) -> list:
    runs = []
    for label in sorted(folder.rglob("label.json")):
        info = json.loads(label.read_text(encoding="utf8"))
        series = json.loads((label.parent / "signals.json").read_text(encoding="utf8"))["minutes"]
        runs.append((info["run"], info["fault"], pattern(series)))
    return runs


if __name__ == "__main__":
    result = judge(load(Path(sys.argv[1])))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=1), encoding="utf8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("distances", "patterns")}, indent=1))
