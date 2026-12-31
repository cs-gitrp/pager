"""Recorded runs -> one small file for the screens.   python make.py RUNS_DIR OUT.json REAL SUSPECT [SUSPECT ...]

Every number comes from the runs. Nothing is smoothed or invented; a missing quarter of a minute stays null.
"""
import json
import sys
from math import log2
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / "packages" / "pager-proof"))
from pager_proof.pattern import CUTS, FEW, FLOOR, LIMIT, SIGNALS, _scale, cell_gap, distance, pattern  # noqa: E402
from pager_proof.repeat import shop_only  # noqa: E402

SHOP = json.loads((HERE.parent / "shop.json").read_text(encoding="utf8"))
PARTS = list(SHOP["parts"])
NAMES = {
    "payment-release": ("payment", "a new release of card payments", "change"), "payment-link": ("payment", "the line from checkout to card payments is blocked", "link"),
    "recommendation-memory": ("recommendation", "you may like has too little memory", "limit"), "database-slow": ("astronomy-db", "the product database is slow", "store"),
    "quote-release": ("quote", "a new release of shipping prices", "change"), "quote-cpu": ("quote", "shipping prices has too little processor", "limit"),
}


def pod_owner(name):
    import re
    return re.sub(r"(-[0-9a-f]{6,10})?-[a-z0-9]{5}$", "", name)


def fine(run: Path) -> dict:
    """part -> how far it is from its own normal every 15 s, 0 = normal, 1 = 63 spreads or more away; and the plain numbers."""
    raw = json.loads((run / "fine.json").read_text(encoding="utf8"))
    span = json.loads((run / "signals.json").read_text(encoding="utf8"))
    ticks = list(range(-60 * span["calm"] + 60, 60 * span["trouble"] + 1, 15))
    out = {}
    for part in PARTS:
        calls = dict(map(tuple, raw["calls"].get(part, [])))
        failed = dict(map(tuple, raw["failed"].get(part, [])))
        calm_calls = [v for t, v in calls.items() if t <= 0]
        cut = next((name for least, name in CUTS if calm_calls and median(calm_calls) >= least and name in raw), None)
        slow = dict(map(tuple, raw[cut].get(part, []))) if cut else {}
        mem = {}
        for pod, values in raw["memory"].items():
            if pod_owner(pod) == part:
                for t, v in values:
                    mem[t] = max(mem.get(t, 0), v)
        plain = {
            "traffic": [round(calls[t], 1) if t in calls else (0 if calls else None) for t in ticks],
            "errors": [round(failed.get(t, 0) / calls[t], 4) if calls.get(t, 0) >= FEW else None for t in ticks],
            "slowness": [round(slow[t], 1) if t in slow and calls.get(t, 0) >= FEW else None for t in ticks],
            "memory": [round(mem[t] / 1048576, 1) if t in mem else None for t in ticks],
        }
        hurt = [0.0] * len(ticks)
        for signal, values in plain.items():
            f = lambda x, signal=signal: _scale(signal, x)
            calm = [f(v) for t, v in zip(ticks, values) if t <= 0 and v is not None]
            if len(calm) < 5 or signal == "memory":
                continue
            mid = median(calm)
            spread = max(1.4826 * median(abs(c - mid) for c in calm), FLOOR[signal])
            for i, v in enumerate(values):
                if v is not None:
                    z = abs(f(v) - mid) / spread
                    if z >= LIMIT:
                        hurt[i] = max(hurt[i], min(1.0, log2(1 + z) / 6))
        out[part] = {**plain, "slownessIs": cut, "hurt": [round(h, 3) for h in hurt]}
    return {"ticks": ticks, "parts": out}


def run(folder: Path, name: str) -> dict:
    where = next(p.parent for p in folder.rglob("label.json") if json.loads(p.read_text())["run"] == name)
    series = json.loads((where / "signals.json").read_text(encoding="utf8"))["minutes"]
    cells = {k: c for k, c in pattern(shop_only(series)).items() if k[0] in PARTS}
    return {"name": name, "cells": cells, **fine(where), "at": json.loads((where / "label.json").read_text())["at"]}


def shown(cells):
    return [{"part": p, "signal": s, "way": c.direction, "size": round(c.size, 3), "minute": c.onset} for (p, s), c in sorted(cells.items(), key=lambda kv: (kv[1].onset, kv[0]))]


def main(folder, out, real, *suspects):
    base = run(Path(folder), real)
    result = {
        "shop": SHOP, "signals": list(SIGNALS), "recordedAt": base["at"],
        "real": {"run": real, "cells": shown(base["cells"]), "ticks": base["ticks"], "parts": base["parts"]}, "suspects": [],
    }
    for name in suspects:
        r = run(Path(folder), name)
        fault = name.rsplit("-", 1)[0]
        part, words, kind = NAMES[fault]
        both = base["cells"].keys() | r["cells"].keys()
        held = [k for k in both if cell_gap(k[1], base["cells"].get(k), r["cells"].get(k)) < 0.5]
        result["suspects"].append({
            "run": name, "part": part, "words": words, "kind": kind, "distance": round(distance(base["cells"], r["cells"]), 3),
            "held": len(held), "of": len(both), "cells": shown(r["cells"]), "ticks": r["ticks"], "parts": r["parts"],
        })
    result["suspects"].sort(key=lambda s: s["distance"])
    Path(out).write_text(json.dumps(result, separators=(",", ":")), encoding="utf8")
    print(out, Path(out).stat().st_size // 1024, "KB;", ", ".join(f"{s['run']} {s['distance']} ({s['held']}/{s['of']})" for s in result["suspects"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
