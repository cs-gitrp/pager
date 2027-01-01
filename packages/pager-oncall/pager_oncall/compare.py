"""Is it the same failure? The real shop beside a copy that was broken on purpose (TRD 9.0, plan step 9, second version).

Two failures are as far apart as their signs are, on average, plus what step 2 adds when services broke in another order. A sign that left its normal on one side only used to count
as entirely different. But with 60 calls a minute a loss of a third lies right on the line between "moved" and "noise", and may fall on either side of it. So now its gap is the part
of the movement that the other side did not show: none of it, and the two are as different as before; all of it, and they are the same.

The marks come from the 24 runs of plan step 2, read over the lengths a live run has (docs/proof/LIVE.md, 1 Jan 2027, in force from the second live run on):
  same       a distance of 0.36 or less. All 18 pairs with the same fault are (the furthest: 0.33); of the 126 pairs with different faults none is, the hard pair left out (the nearest: 0.40)
  close      up to 0.45: not enough. Another copy is broken, and the middle of the two counts
  lead       the next best suspect must be 0.20 further away. Otherwise nobody can tell the two apart
Two troubles in one service can come as near as 0.09 to each other. That is known (step 2's hard pair), so there the answer is "can't tell".
"""
from __future__ import annotations
from statistics import median

from pager_proof.pattern import _scale, cell_gap, pattern, swapped
from pager_proof.repeat import shop_only

from .words import PARTS

SAME, CLOSE, LEAD = 0.36, 0.45, 0.20
LEAST = 6          # minutes of trouble both must have


def series(minutes: dict, take: int | None = None) -> dict:
    cut = {part: {signal: {"calm": v["calm"], "trouble": v["trouble"][:take]} for signal, v in signals.items()} for part, signals in minutes.items()}
    return {part: signals for part, signals in shop_only(cut).items() if part in PARTS}


def shown(signal: str, minutes: dict | None, cell) -> float | None:
    """How far this side went the same way over the same minutes, in the unit of the cell's size. Below zero: the other way. None: not recorded."""
    calm = [_scale(signal, x) for x in (minutes or {}).get("calm", []) if x is not None]
    then = [_scale(signal, x) for x in (minutes or {}).get("trouble", [])[cell.onset:] if x is not None]
    return None if len(calm) < 3 or len(then) < 2 else (median(then) - median(calm)) * cell.direction


def length(minutes: dict) -> int:
    return max((len(v["trouble"]) for signals in minutes.values() for v in signals.values()), default=0)


def compare(real: dict, copy: dict, take: int | None = None) -> dict:
    """Two windows of minutes -> how far apart, and sign by sign what moved in each. Only as many minutes of trouble as both have."""
    take = min(length(real), length(copy), take or 99)
    x, y = series(real, take), series(copy, take)
    a, b, signs = pattern(x), pattern(y), []
    show = lambda c: c and {"way": c.direction, "size": round(c.size, 3), "minute": c.onset}                       # noqa: E731
    for part, signal in sorted(a.keys() | b.keys(), key=lambda k: (min(c.onset for c in (a.get(k), b.get(k)) if c), k)):
        p, q = a.get((part, signal)), b.get((part, signal))
        sign = {"part": part, "signal": signal, "real": show(p), "copy": show(q), "gap": cell_gap(signal, p, q)}
        if p is None or q is None:                            # it left its normal on one side only: how much of that did the other side show?
            there = shown(signal, (x if p is None else y).get(part, {}).get(signal), p or q)
            if there is not None:
                sign["gap"] = 1 - max(0.0, min(1.0, there / (p or q).size))
                sign["faint"] = round(there, 3)
        signs.append(sign)
    far = sum(s["gap"] for s in signs) / len(signs) + swapped(a, b) if signs else 1.0
    for s in signs:
        s["gap"] = round(s["gap"], 3)
    return {"distance": round(far, 3), "minutes": take, "calm": not b, "held": sum(s["gap"] < 0.5 for s in signs), "of": len(signs), "signs": signs}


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
