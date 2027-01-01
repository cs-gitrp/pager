"""The second prediction of LIVE.md, judged.   PYTHONPATH=packages/pager-oncall:packages/pager-proof python docs/proof/predict.py results/live/fresh-2.json results/live/prediction-2.json [FOLDER of recordings]

With a FOLDER the minutes are first gathered from its recordings (label.json, signals.json) into the first file. Each new recording is once the real shop; step 2's are the copies; three lengths, as live.
Every question is counted once: when the true trouble isn't suspected there is no copy of it to choose."""
import json
import sys
from itertools import combinations
from pathlib import Path

from pager_oncall.alike import unlike
from pager_oncall.compare import compare, verdicts

ROOT, NEW, OUT = Path(__file__).resolve().parents[2], Path(sys.argv[1]), Path(sys.argv[2])
AT = {"quote-release": ["quote"], "quote-cpu": ["quote"], "payment-release": ["payment"], "payment-link": ["checkout", "payment"], "recommendation-memory": ["recommendation"], "database-slow": ["astronomy-db"]}
LENGTHS = ((10, 12), (8, 8), (8, 7))
if len(sys.argv) > 3:
    found = {}
    for p in sorted(Path(sys.argv[3]).rglob("signals.json")):
        label = json.loads((p.parent / "label.json").read_text())
        usual = p.parent.name.rsplit("-", 1)[0].find("=") < 0          # the recorder names a strength only if it isn't the usual one
        found[f"{label['fault']}{'' if usual else '=' + str(label['strength'])}-{label['copy']}"] = json.loads(p.read_text())["minutes"]
    NEW.write_text(json.dumps(found, separators=(",", ":")) + "\n", encoding="utf8", newline="\n")


def recorded(minutes: str, took: str) -> dict:
    m, t = (json.loads((ROOT / "results" / f).read_text(encoding="utf8")) for f in (minutes, took))
    return {r: {p: s | ({"took": t[r][p]} if p in t[r] else {}) for p, s in parts.items()} for r, parts in m.items()}


fault = lambda name: name.rsplit("-", 1)[0].split("=")[0]
cut = lambda run, calm, trouble: {p: {s: {"calm": v["calm"][-calm:], "trouble": v["trouble"][:trouble]} for s, v in by.items()} for p, by in run.items()}
new = json.loads(NEW.read_text(encoding="utf8"))
before = recorded("step2/minutes.json", "step2/took.json") | {f"fresh {k}": v for k, v in recorded("live/fresh-1-minutes.json", "live/fresh-1-took.json").items()}
copies = {n: m for n, m in before.items() if fault(n) in AT}
counts, rows = {}, []
for calm, trouble in LENGTHS:
    short = {n: cut(m, calm, trouble) for n, m in copies.items()}
    for real, run in new.items():
        far = {c: compare(cut(run, calm, trouble), m, accused=AT[fault(c)]) for c, m in short.items()}
        wrong = {}
        for c, d in far.items():
            if fault(c) != fault(real):
                wrong.setdefault(fault(c), []).append(d)
        kind = "another strength" if "=" in real else "as strong as before"
        for copy in [None, *(c for c in far if fault(c) == fault(real))]:
            v = verdicts(wrong | ({fault(real): [far[copy]]} if copy else {}))
            said = "right" if v["cause"] == fault(real) else "wrong" if v["cause"] else "none"
            key = f"{kind}, {'suspected' if copy else 'not suspected'}"
            counts.setdefault(key, {}).setdefault(said, 0)
            counts[key][said] += 1
            d = far[copy] if copy else {}
            rows.append({"real": real, "copy": copy, "minutes": [calm, trouble], "said": said, "cause": v["cause"], "why": v["why"], "distance": d.get("distance"), "apart": d.get("apart"),
                         "own": [f"{s['signal']} {s['real']} against {s['copy']}" for s in d.get("own", [])], "nearest wrong": min((w["distance"], f) for f, ws in wrong.items() for w in ws)})
ill = [(a, b, u) for a in new for b in before if (u := unlike(new[a], before[b]))] + [(a, b, u) for a, b in combinations(new, 2) if (u := unlike(new[a], new[b]))]
like = {"pairs with the 28": len(new) * len(before), "pairs with each other": len(new) * (len(new) - 1) // 2, "called unlike": len(ill), "which": [[a, b, [f"{x['part']} {x['what']} {x['real']} {x['copy']}" for x in u]] for a, b, u in ill]}
OUT.write_text(json.dumps({"what": "docs/proof/LIVE.md, the fourth version and its prediction (1 January 2027, 13:28 UTC), and that of the likeness (13:35 UTC)", "recordings": list(new), "counts": counts, "alike": like, "rows": rows}, indent=1) + "\n", encoding="utf8", newline="\n")
print(json.dumps({"recordings": list(new), "counts": counts, "alike": like}, indent=1))
for r in rows:
    if r["said"] == "wrong" or (r["said"] == "none" and r["copy"]):
        print(r)
