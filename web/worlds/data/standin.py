"""Until the counted runs exist: give the converter's output a second copy of the real failure, slightly late and slightly different.
It is marked "standIn" and every screen must say so. Deleted from use the day two real copies of one fault exist.   python standin.py IN.json OUT.json"""
import copy
import json
import random
import sys

from make import NAMES

d = json.load(open(sys.argv[1], encoding="utf8"))
rng = random.Random(7)
s = copy.deepcopy(d["real"])
late = {p: rng.choice([0, 0, 1, 1, 2]) for p in s["parts"]}
for part, track in s["parts"].items():
    k = late[part]
    scale = rng.uniform(0.92, 1.08)
    for name, values in track.items():
        if not isinstance(values, list):
            continue
        moved = values[:k] + values[: len(values) - k] if k else list(values)
        if name == "hurt":
            moved = [min(1.0, round(v * scale, 3)) for v in moved]
        track[name] = moved
for c in s["cells"]:
    c["minute"] += rng.choice([0, 0, 0, 1])
gaps = [0.5 * min(1, abs(a["size"] - b["size"]) / (.5 if a["signal"] == "errors" else 3)) + 0.5 * min(1, abs(a["minute"] - b["minute"]) / 5) for a, b in zip(d["real"]["cells"], s["cells"])]
part, words, kind = NAMES[d["real"]["run"].rsplit("-", 1)[0]]
d["suspects"].insert(0, {"run": "STAND-IN", "part": part, "words": words, "kind": kind, "distance": round(sum(gaps) / len(gaps), 3),
                         "held": sum(g < 0.5 for g in gaps), "of": len(gaps), "standIn": True, **{k: s[k] for k in ("cells", "ticks", "parts")}})
d["standIn"] = "The matching copy is made up from the real run until two real copies of one fault exist."
json.dump(d, open(sys.argv[2], "w", encoding="utf8"), separators=(",", ":"))
