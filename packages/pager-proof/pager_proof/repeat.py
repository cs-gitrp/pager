"""Plan step 2: does the same fault fail the same way twice?   python -m pager_proof.repeat RUNS_DIR OUT.json

Reads one folder per run (signals.json and label.json). The marks are in docs/proof/REPEAT.md and were written before the first run.
"""
from __future__ import annotations
import json
import random
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from .pattern import pattern, distance, readable, signals

MARK = 0.90
SHUFFLES = 10_000
COPIES = 3
# Each fault, and the service that must show it: its own, or its caller where it can't see its own trouble. The database reports no calls,
# and a quote service short of processor answers quickly once it gets to a call: the queue is outside, where only shipping feels it.
TARGET = {"payment-release": "payment", "payment-link": "checkout", "recommendation-memory": "recommendation",
          "database-slow": "product-catalog", "quote-release": "quote", "quote-cpu": "shipping"}
ALONE, TOUCHED = "none", "quote-same"         # nothing done; a new release of quote that changes nothing
CUSTOMER = ("frontend", "frontend-proxy", "checkout")     # where customers would notice
CALM_CELLS = 2                                # the copies left alone may have this many stray cells between them, none of them the customers'
NEAR = {"same service (quote)": ("quote-release", "quote-cpu"), "same victims (payment)": ("payment-release", "payment-link")}
# The shop's own parts. Our measuring tools, the visitors and Kubernetes itself are not part of a failure.
SHOP = frozenset("accounting ad astronomy-db cart checkout currency email fraud-detection frontend frontend-proxy image-provider kafka payment "
                 "product-catalog quote recommendation shipping valkey-cart".split())


def auc(same: list, other: list) -> float:
    """How often two copies of one fault are closer than two of different faults. A tie counts half."""
    wins = sum((s < o) + 0.5 * (s == o) for s in same for o in other)
    return wins / (len(same) * len(other))


def split(labels: list, gaps: dict, keep=None) -> tuple:
    same: list[float] = []
    other: list[float] = []
    for i, j in combinations(range(len(labels)), 2):
        if keep and (labels[i] not in keep or labels[j] not in keep):
            continue
        (same if labels[i] == labels[j] else other).append(gaps[i, j])
    return same, other


def names_only(a: dict, b: dict) -> float:
    """The lazy measure to beat: which services moved, and nothing about how."""
    x, y = {s for s, _ in a}, {s for s, _ in b}
    return 1 - len(x & y) / len(x | y) if x | y else 1.0


def judge(runs: list, shuffles: int = SHUFFLES, seed: int = 2, target: dict = TARGET, copies: int = COPIES, controls: tuple = (ALONE, TOUCHED)) -> dict:
    """runs: [(name, fault or 'none', pattern)]"""
    broken = [r for r in runs if r[1] in target]
    labels = [r[1] for r in broken]
    count = Counter(r[1] for r in runs)
    short = {f: count[f] for f in (*target, *controls) if count[f] != copies}
    silent = [n for n, f, p in broken if not any(s == target[f] for s, _ in p)]
    void = [f"{f}: {n} runs, not {copies}" for f, n in short.items()] + [f"{n}: the fault doesn't show where it must" for n in silent]

    if void:                                  # no score: a number that doesn't count must not be there to tempt anybody
        return {"verdict": "void", "void": void, "patterns": {n: readable(p) for n, _, p in runs}}

    pairs = list(combinations(range(len(broken)), 2))
    gaps = {(i, j): distance(broken[i][2], broken[j][2]) for i, j in pairs}
    lazy = {(i, j): names_only(broken[i][2], broken[j][2]) for i, j in pairs}
    score = auc(*split(labels, gaps))
    rng, best, reached = random.Random(seed), 0.0, 0
    for _ in range(shuffles):
        mixed = labels[:]
        rng.shuffle(mixed)
        if all(mixed[i] == mixed[j] for i, j in pairs if labels[i] == labels[j]):
            continue                          # the same grouping under other names is not a shuffle
        s = auc(*split(mixed, gaps))
        best, reached = max(best, s), reached + (s >= score)
    # How much does it hang on one run? Leave each out in turn.
    without = {}
    for k in range(len(broken)):
        idx = [i for i in range(len(broken)) if i != k]
        sub = {(a, b): gaps[idx[a], idx[b]] for a, b in combinations(range(len(idx)), 2)}
        if all(split([labels[i] for i in idx], sub)):
            without[broken[k][0]] = auc(*split([labels[i] for i in idx], sub))
    near = {name: {"score": auc(*split(labels, gaps, keep)), "names_only": auc(*split(labels, lazy, keep))}
            for name, keep in NEAR.items() if all(labels.count(f) > 1 for f in keep)}

    def quiet(which):
        them = [(n, p) for n, f, p in runs if f == which]
        stray = {n: [f"{s} {g}" for s, g in p] for n, p in them}
        return {"stray": stray, "ok": bool(them) and sum(map(len, stray.values())) <= CALM_CELLS and not any(s in CUSTOMER for _, p in them for s, _ in p)}
    alone, touched = quiet(ALONE), quiet(TOUCHED)
    marks = {"1 same closer than different": score >= MARK, "2 above every shuffle": score > best, "3 left alone stays calm": alone["ok"]}
    return {
        "verdict": "passed" if all(marks.values()) else "failed", "marks": marks,
        "score": score, "mark": MARK, "names_only": auc(*split(labels, lazy)), "worst_without_one_run": min(without.items(), key=lambda kv: kv[1], default=None),
        "shuffled_best": best, "shuffled_reached": reached, "shuffles": shuffles,
        "near_pairs": near, "hard_pair_passed": near.get("same service (quote)", {}).get("score", 0.0) >= MARK,
        "left_alone": alone, "harmless_release": touched,
        "customers_noticed": {n: any(s in CUSTOMER for s, _ in p) for n, _, p in broken},
        "distances": [[broken[i][0], broken[j][0], round(g, 4)] for (i, j), g in gaps.items()],
        "patterns": {n: readable(p) for n, _, p in runs},
    }


def shop_only(minutes: dict) -> dict:
    return {service: signals(raw) for service, raw in minutes.items() if service in SHOP}


def load(folder: Path) -> list:
    runs = []
    for label in sorted(folder.rglob("label.json")):
        info = json.loads(label.read_text(encoding="utf8"))
        recorded = json.loads((label.parent / "signals.json").read_text(encoding="utf8"))["minutes"]
        runs.append((info["run"], info["fault"], pattern(shop_only(recorded))))
    return runs


if __name__ == "__main__":
    result = judge(load(Path(sys.argv[1])))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=1), encoding="utf8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("distances", "patterns")}, indent=1))
