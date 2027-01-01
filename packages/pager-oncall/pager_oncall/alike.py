"""Was the copy like the real shop before it was broken? If not, what happens to it afterwards says nothing, and that copy doesn't count.

Only the calm minutes are read. The marks were set on 1 Jan 2027 on the calm minutes of 28 recordings, 378 pairs of healthy shops on machines of their own. Between any two of them:
  calls a minute   at most 1.25 times as many in any part                        mark: 1.5 times
  failures         none anywhere                                                 mark: 2 more in 100
  time             the typical call and the slowest in twenty at most 14 ms apart   mark: twice as long and 20 ms more
  version          the same everywhere, but for what was changed in the shop, which goes on the copies one by one
"""
from __future__ import annotations
from statistics import median

from .words import PARTS

CALLS, FAIL, TIMES, MS = 1.5, 0.02, 2.0, 20.0
RARE = 3            # calls a minute: below that a part says too little


def usual(signals: dict, which: str) -> float | None:
    seen = [v for v in signals.get(which, {}).get("calm", []) if v is not None]
    return median(seen) if len(seen) >= 3 else None


def unlike(real: dict, copy: dict, here: dict | None = None, there: dict | None = None, changed: list[str] | tuple = ()) -> list[dict]:
    """What was different before anything was broken: [] is as it should be. real, copy: minutes(); here, there: {part: version}; changed: parts that were changed in the shop."""
    out = []
    for part in PARTS:
        x, y = real.get(part, {}), copy.get(part, {})
        if usual(x, "traffic") is None:
            continue                                         # the shop's own reading has a gap here: that says nothing about the copy
        a, b = usual(x, "traffic") or 0.0, usual(y, "traffic") or 0.0
        if max(a, b) < RARE:
            continue
        if max(a, b) > CALLS * min(a, b):
            out.append({"part": part, "what": "calls", "real": round(a, 1), "copy": round(b, 1)})
            continue                                         # with other traffic the rest differs anyway
        bad, worse = usual(x, "errors") or 0.0, usual(y, "errors") or 0.0
        if abs(bad - worse) > FAIL:
            out.append({"part": part, "what": "failures", "real": round(bad, 3), "copy": round(worse, 3)})
        for which in ("p50", "p95"):
            p, q = usual(x, which), usual(y, which)
            if p is not None and q is not None and abs(p - q) > MS and max(p, q) > TIMES * min(p, q):
                out.append({"part": part, "what": "time", "real": round(p, 1), "copy": round(q, 1)})
                break
    for part in sorted((here or {}).keys() & (there or {}).keys() - set(changed)):
        if here and there and here[part] != there[part]:
            out.append({"part": part, "what": "version", "real": here[part], "copy": there[part]})
    return out
