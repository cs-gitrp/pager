"""Is it the same failure? The real shop beside a copy that was broken on purpose (TRD 9.0, plan step 9, third version).

Two failures are as far apart as their signs are, on average, plus what step 2 adds when services broke in another order. A sign that left its normal on one side only used to count
as entirely different. But with 60 calls a minute a loss of a third lies right on the line between "moved" and "noise", and may fall on either side of it. So now its gap is the part
of the movement that the other side did not show: none of it, and the two are as different as before; all of it, and they are the same.

The marks come from the 24 runs of plan step 2, read over the lengths a live run has (docs/proof/LIVE.md, 1 Jan 2027, in force from the second live run on):
  same       a distance of 0.36 or less. All 18 pairs with the same fault are (the furthest: 0.33); of the 126 pairs with different faults none is, the hard pair left out (the nearest: 0.40)
  close      up to 0.45: not enough. Another copy is broken, and the middle of the two counts
  lead       the next best suspect must be 0.20 further away. Otherwise nobody can tell the two apart
Two troubles in one service can come as near as 0.09 to each other, because everybody around it suffers alike. So a second question is asked, of the accused part alone (third version,
1 Jan 2027, in force from the third live run on): does it answer its callers the same way? Its errors, and how slow its slower and its middle calls are, in a typical minute. If half the
calls of one are slow and only a few of the other's, it is the right part and the wrong trouble.
  own        a difference of 0.5 or less in every one of these. On step 2's runs the same trouble never goes beyond 0.35, another trouble in the same part is always at 1.0
A part that nobody calls, or that answers as always, can't be asked this. Then other troubles in it aren't ruled out, and the question says so.
"""
from __future__ import annotations
from statistics import median

from pager_proof.pattern import CUTS, FEW, FLOOR, LIMIT, _scale, cell_gap, pattern, swapped
from pager_proof.repeat import shop_only

from .words import PARTS

SAME, CLOSE, LEAD, OWN = 0.36, 0.45, 0.20, 0.5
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


def moved(signal: str, v: dict) -> tuple[float, bool] | None:
    """(how far a typical minute of trouble is from a typical quiet one, whether that is beyond its normal). None: too few minutes to say."""
    calm, then = ([_scale(signal, x) for x in v[k] if x is not None] for k in ("calm", "trouble"))
    if len(calm) < 3 or len(then) < 3:
        return None
    mid = median(calm)
    far = median(then) - mid
    return far, abs(far) >= LIMIT * max(1.4826 * median(abs(x - mid) for x in calm), FLOOR[signal])


def answers(signals: dict) -> dict:
    """How one part answers its callers: its errors, and its slowness at every cut that rests on enough calls, in minutes with enough calls."""
    calls = signals.get("traffic")
    known = [c for c in (calls or {}).get("calm", []) if c is not None]
    if not known:
        return {}
    usual = median(known)
    keep = lambda v: {k: [x if c is not None and c >= FEW else None for x, c in zip(v[k], calls[k])] for k in ("calm", "trouble")}          # noqa: E731
    return {s: keep(signals[s]) for s in ("errors", *(name for least, name in CUTS if usual >= least)) if s in signals}


def own(real: dict, copy: dict, parts: list[str], take: int) -> list[dict]:
    """The accused part, here and there. Only what moved on at least one side; the gap is the share of the larger movement that the other side didn't show."""
    out = []
    for part in parts:
        x, y = (answers({s: {"calm": v["calm"], "trouble": v["trouble"][:take]} for s, v in side.get(part, {}).items()}) for side in (real, copy))
        for name in x.keys() & y.keys():
            signal = name if name in FLOOR else "slowness"
            a, b = moved(signal, x[name]), moved(signal, y[name])
            if a and b and (a[1] or b[1]):
                most = max(abs(a[0]), abs(b[0]))
                out.append({"part": part, "signal": name, "real": round(a[0], 3), "copy": round(b[0], 3), "gap": round(min(1.0, abs(a[0] - b[0]) / most), 3)})
    return sorted(out, key=lambda s: (-s["gap"], s["part"], s["signal"]))


def compare(real: dict, copy: dict, take: int | None = None, accused: list[str] | tuple = ()) -> dict:
    """Two windows of minutes -> how far apart, and sign by sign what moved in each. Only as many minutes of trouble as both have. accused: the parts the copy was broken at."""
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
    at = own(real, copy, list(accused), take)
    return {"distance": round(far, 3), "minutes": take, "calm": not b, "held": sum(s["gap"] < 0.5 for s in signs), "of": len(signs), "signs": signs,
            "own": at, "apart": at[0]["gap"] if at else None}


def verdicts(found: dict[str, list[dict]]) -> dict:
    """{suspect: [what compare() said of each copy broken that way]} -> {"cause": suspect or None, "why", "each": {suspect: same | close | part | other | calm}, "lead"}

    part: everybody around it fails as in the real shop, but the accused part itself doesn't. The right part, another trouble. It can't be the cause, and it doesn't stand in the way of one."""
    far = {s: median(c["distance"] for c in them) for s, them in found.items() if them}
    apart = {s: median(known) if (known := [c["apart"] for c in found[s] if c.get("apart") is not None]) else 0.0 for s in far}
    each = {s: "calm" if all(c["calm"] for c in found[s]) else "other" if d > CLOSE else "part" if apart[s] > OWN else "same" if d <= SAME else "close" for s, d in far.items()}
    order = sorted((s for s in far if each[s] != "part"), key=far.get)
    if not order or each[order[0]] != "same":
        why = "close" if order and each[order[0]] == "close" else "part" if "part" in each.values() else "none"
        return {"cause": None, "why": why, "each": each, "far": far, "lead": None}
    lead = round(far[order[1]] - far[order[0]], 3) if len(order) > 1 else None
    if lead is not None and lead < LEAD:
        return {"cause": None, "why": "two", "each": each, "far": far, "lead": lead, "two": order[:2]}
    return {"cause": order[0], "why": "", "each": each, "far": far, "lead": lead}
