"""Is it the same failure? The real shop beside a copy that was broken on purpose (TRD 9.0, plan step 9, first version).

The marks come from the 24 runs of plan step 2 and were written down before the first live run (1 Jan 2027, docs/proof/LIVE.md):
  same       a distance of 0.45 or less. Of the 18 pairs with the same fault 16 were; of the 126 pairs with different faults none was, the hard pair below left out (the nearest: 0.469)
  close      up to 0.55: not enough. Another copy is broken, and the middle of the two counts
  lead       the next best suspect must be 0.20 further away. Otherwise nobody can tell the two apart
Two troubles in one service can come as near as 0.09 to each other. That is known (step 2's hard pair), so there the answer is "can't tell".
"""
from __future__ import annotations
from statistics import median

from pager_proof.pattern import cell_gap, distance, pattern
from pager_proof.repeat import shop_only

from .words import PARTS

SAME, CLOSE, LEAD = 0.45, 0.55, 0.20
LEAST = 6          # minutes of trouble both must have


def cells(minutes: dict, take: int | None = None) -> dict:
    cut = {part: {signal: {"calm": v["calm"], "trouble": v["trouble"][:take]} for signal, v in signals.items()} for part, signals in minutes.items()}
    return {k: c for k, c in pattern(shop_only(cut)).items() if k[0] in PARTS}


def length(minutes: dict) -> int:
    return max((len(v["trouble"]) for signals in minutes.values() for v in signals.values()), default=0)


def compare(real: dict, copy: dict) -> dict:
    """Two windows of minutes -> how far apart, and sign by sign what moved in each. Only as many minutes of trouble as both have."""
    take = min(length(real), length(copy))
    a, b = cells(real, take), cells(copy, take)
    show = lambda c: c and {"way": c.direction, "size": round(c.size, 3), "minute": c.onset}                       # noqa: E731
    signs = [{"part": p, "signal": s, "real": show(a.get((p, s))), "copy": show(b.get((p, s))), "gap": round(cell_gap(s, a.get((p, s)), b.get((p, s))), 3)}
             for p, s in sorted(a.keys() | b.keys(), key=lambda k: (min(c.onset for c in (a.get(k), b.get(k)) if c), k))]
    return {"distance": round(distance(a, b), 3), "minutes": take, "calm": not b, "held": sum(s["gap"] < 0.5 for s in signs), "of": len(signs), "signs": signs}


def verdicts(found: dict[str, list[dict]]) -> dict:
    """{suspect: [what compare() said of each copy broken that way]} -> {"cause": suspect or None, "why", "each": {suspect: same | close | other | calm}, "lead"}"""
    far = {s: median(c["distance"] for c in them) for s, them in found.items() if them}
    each = {s: "calm" if all(c["calm"] for c in found[s]) else "same" if d <= SAME else "close" if d <= CLOSE else "other" for s, d in far.items()}
    order = sorted(far, key=far.get)
    if not order or each[order[0]] != "same":
        return {"cause": None, "why": "close" if order and each[order[0]] == "close" else "none", "each": each, "far": far, "lead": None}
    lead = round(far[order[1]] - far[order[0]], 3) if len(order) > 1 else None
    if lead is not None and lead < LEAD:
        return {"cause": None, "why": "two", "each": each, "far": far, "lead": lead, "two": order[:2]}
    return {"cause": order[0], "why": "", "each": each, "far": far, "lead": lead}
