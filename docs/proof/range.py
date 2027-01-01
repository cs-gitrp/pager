"""How far could the score of step 2 lie off? Added on 1 Jan 2027, after the result.   PYTHONPATH=packages/pager-proof python docs/proof/range.py results/step2/range.json

The 2,430 comparisons come from 18 runs, and those from 6 faults, so they lean on each other. What could have been otherwise is which faults we picked. So whole faults are drawn again, 6 out of our 6, 10,000 times.
A fault that is drawn twice is never held against itself."""
import json
import random
import sys
from itertools import combinations
from pathlib import Path

from pager_proof.pattern import distance, pattern
from pager_proof.repeat import TARGET, auc, names_only, shop_only

ROOT = Path(__file__).resolve().parents[2]
of = {r: r.rsplit("-", 1)[0] for r in json.loads((ROOT / "results/step2/minutes.json").read_text(encoding="utf8"))}
runs = {r: pattern(shop_only(m)) for r, m in json.loads((ROOT / "results/step2/minutes.json").read_text(encoding="utf8")).items() if of[r] in TARGET}
ours, lazy = ({frozenset((a, b)): far(runs[a], runs[b]) for a, b in combinations(runs, 2)} for far in (distance, names_only))


def score(faults, far) -> float:
    them = {f: [r for r in runs if of[r] == f] for f in faults}
    return auc([far[frozenset(p)] for f in faults for p in combinations(them[f], 2)], [far[frozenset((a, b))] for f, g in combinations(faults, 2) if f != g for a in them[f] for b in them[g]])


faults, rng, drawn = sorted(TARGET), random.Random(1), []
while len(drawn) < 10_000:
    again = rng.choices(faults, k=len(faults))
    if len(set(again)) > 1:
        drawn.append((score(again, ours), score(again, lazy)))
mid = lambda v: [round(sorted(v)[int(p * len(v))], 3) for p in (0.025, 0.975)]
out = {"score": round(score(faults, ours), 3), "names only": round(score(faults, lazy), 3), "range": mid([a for a, _ in drawn]), "names only, range": mid([b for _, b in drawn]),
       "ours minus names only, range": mid([a - b for a, b in drawn]), "draws under 0.90": round(sum(a < 0.9 for a, _ in drawn) / len(drawn), 3),
       "without one fault": {f: round(score([g for g in faults if g != f], ours), 3) for f in faults}}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf8")
print(json.dumps(out, indent=1))
